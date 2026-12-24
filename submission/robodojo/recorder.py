"""Records everything that moves in a RoboDojo episode, at full precision, so that it can be shown again in 3D without
the simulator.

    recorder = Recorder(env, assets_dir)   # after the scene is reset, before the first action
    recorder.step(action)                  # after every env.take_action(action)
    recorder.save(states_path, scene_path)

``scene`` (USD) is the scene as the episode began: every object, light, camera and material, with references into
RoboDojo's own assets. ``states`` (npz) is what changes after that. Row 0 is the start, row t the state after control
step t (25 Hz, the rate RoboDojo acts and films at). Nothing is rounded: poses are PhysX's own float32 values.

    bodies            (B,)          prim path of every rigid body, robot links included
    poses             (T+1, B, 7)   world position (m) and orientation (w, x, y, z)
    velocities        (T+1, B, 6)   linear and angular velocity
    frames, frame_poses             the same for objects PhysX holds no body of, read from the USD stage
    joints/<i>/...                  per articulation: names, positions, velocities and position targets
    points/<i>/values               per cloth its vertices, per liquid its particles, in the prim's own frame
    points/<i>/to_world             (T+1, 4, 4) where that frame is (USD's row vectors: world = value * matrix)
    actions, action_names           the joint command of every control step
    scores            (T+1,)        RoboDojo's process score so far (0-100, before the success gate)
    events            JSON          other changes of the scene (visibility, material, light) and the step they came at

The recorder only reads. It is never shown to the agent.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

# written every physics step for whatever moves; the poses and points above hold them
MOTION = ("xformOp:", "xformOpOrder", "points", "positions", "velocities", "orientations", "physics:", "physx", "physxParticle",
          "state:", "drive:", "extent", "normals", "protoIndices", "faceVertex", "accelerations", "angularVelocities")


def _numpy(x):
    return np.array(x.detach().cpu().numpy() if hasattr(x, "detach") else x)


class Recorder:
    def __init__(self, env, assets_dir):
        import omni.usd
        from isaacsim.core.simulation_manager import SimulationManager
        from pxr import Sdf, Tf, Usd, UsdGeom, UsdPhysics

        self.env, self.assets_dir = env, os.path.realpath(assets_dir) + "/"
        self.stage = omni.usd.get_context().get_stage()
        self._Usd, self._UsdGeom = Usd, UsdGeom
        self.view = SimulationManager.get_physics_sim_view()

        bodies, roots, self.point_prims = [], [], []
        for prim in self.stage.Traverse():
            if prim.HasAPI(UsdPhysics.RigidBodyAPI) and UsdPhysics.RigidBodyAPI(prim).GetRigidBodyEnabledAttr().Get() is not False:
                bodies.append(prim.GetPath().pathString)
            if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
                roots.append(prim.GetPath().pathString)
            if prim.IsA(UsdGeom.PointInstancer):
                self.point_prims.append(("positions", prim))
            elif prim.IsA(UsdGeom.Mesh) and any("ParticleCloth" in s for s in prim.GetAppliedSchemas()):
                self.point_prims.append(("points", prim))
        self.body_view = self.view.create_rigid_body_view(bodies) if bodies else None
        self.bodies = list(self.body_view.prim_paths) if self.body_view else []

        self.articulations = []
        for root in roots:
            try:
                view = self.view.create_articulation_view(root)
                if view is not None and view.count == 1 and view.max_dofs > 0:
                    self.articulations.append((root, list(view.shared_metatype.dof_names), view))
            except Exception as e:  # an articulation PhysX dropped (a disabled one): its links are in bodies if they move
                print(f"[recorder] no articulation view of {root}: {e}", flush=True)

        # scene objects without a rigid body: they stay where they are, unless a task moves them through USD
        self.frame_prims = []
        for key, obj in env.scene_manager.get_objects().items():
            path = getattr(obj, "usd_prim_path", None) or getattr(obj, "_prim_path", None) or getattr(obj, "prim_path", None)
            prim = self.stage.GetPrimAtPath(path) if path else None
            if prim and prim.IsValid() and not any(b == path or b.startswith(path + "/") for b in self.bodies):
                self.frame_prims.append(prim)
        self.objects = {}
        for key, obj in env.scene_manager.get_objects().items():
            self.objects[key.split("_", 1)[1]] = getattr(obj, "usd_prim_path", None) or getattr(obj, "_prim_path", None)

        self.poses, self.velocities, self.frame_poses, self.actions, self.scores = [], [], [], [], []
        self.joints = [{"positions": [], "velocities": [], "targets": []} for _ in self.articulations]
        self.points = [[] for _ in self.point_prims]
        self.point_frames = [[] for _ in self.point_prims]
        self.action_names, self.events = None, []

        self.scene = self._scene(Sdf)
        self._read()
        self._notice = Tf.Notice.Register(Usd.Notice.ObjectsChanged, self._changed, self.stage)

    def _scene(self, Sdf):
        """The stage's own layers as one, its references kept and made relative to the assets folder."""
        from pxr import UsdUtils

        layer = UsdUtils.FlattenLayerStack(self.stage)

        def portable(path):
            full = os.path.realpath(path) if path.startswith("/") else path  # RoboDojo writes .../env/../Assets/...
            return "Assets/" + full[len(self.assets_dir):] if full.startswith(self.assets_dir) else path

        UsdUtils.ModifyAssetPaths(layer, portable)
        return layer

    def _changed(self, notice, stage):
        for path in list(notice.GetChangedInfoOnlyPaths()) + list(notice.GetResyncedPaths()):
            if not path.IsPropertyPath():
                if path in notice.GetResyncedPaths() and "/Render" not in path.pathString:
                    self.events.append([len(self.actions), "resync", path.pathString, bool(stage.GetPrimAtPath(path))])
                continue
            if path.name.startswith(MOTION) or path.pathString.startswith(("/Render", "/OmniverseKit")):
                continue
            prop = stage.GetPropertyAtPath(path)
            value = None
            if prop:
                value = prop.Get() if hasattr(prop, "Get") else [p.pathString for p in prop.GetTargets()]
            event = [len(self.actions), "set", path.pathString, value if isinstance(value, (bool, int, float, str, list)) else str(value)[:200]]
            if not self.events or self.events[-1] != event:
                self.events.append(event)

    def _read(self):
        if self.body_view:
            pose = _numpy(self.body_view.get_transforms()).reshape(-1, 7).astype(np.float32)
            self.poses.append(pose[:, [0, 1, 2, 6, 3, 4, 5]])  # PhysX gives x, y, z, w
            self.velocities.append(_numpy(self.body_view.get_velocities()).reshape(-1, 6).astype(np.float32))
        if self.frame_prims:
            cache, rows = self._UsdGeom.XformCache(self._Usd.TimeCode.Default()), []
            for prim in self.frame_prims:
                m = cache.GetLocalToWorldTransform(prim).RemoveScaleShear()
                q = m.ExtractRotationQuat()
                rows.append([*m.ExtractTranslation(), q.GetReal(), *q.GetImaginary()])
            self.frame_poses.append(np.array(rows, dtype=np.float64))
        for (_, _, view), log in zip(self.articulations, self.joints):
            log["positions"].append(_numpy(view.get_dof_positions()).reshape(-1).astype(np.float32))
            log["velocities"].append(_numpy(view.get_dof_velocities()).reshape(-1).astype(np.float32))
            log["targets"].append(_numpy(view.get_dof_position_targets()).reshape(-1).astype(np.float32))
        cache = self._UsdGeom.XformCache(self._Usd.TimeCode.Default())
        for (name, prim), log, frames in zip(self.point_prims, self.points, self.point_frames):
            value = prim.GetAttribute(name).Get()
            log.append(np.array(value, dtype=np.float32) if value is not None else np.zeros((0, 3), np.float32))
            # PhysX keeps a cloth's vertices around the middle of its box and moves the prim instead
            frames.append(np.array(cache.GetLocalToWorldTransform(prim), dtype=np.float64))
        manager = self.env.reward_manager
        try:
            self.scores.append(float(manager.get_score(reward_lst=[0.0])[0]))
        except Exception:
            self.scores.append(float("nan"))

    def step(self, action):
        if self.action_names is None:
            self.action_names = [f"{key}/{i}" for key in sorted(action) for i in range(len(np.atleast_1d(action[key])))]
        self.actions.append(np.concatenate([np.atleast_1d(np.asarray(action[key], dtype=np.float64)) for key in sorted(action)]))
        self._read()

    def arrays(self):
        out = {
            "bodies": np.array(self.bodies), "poses": np.array(self.poses), "velocities": np.array(self.velocities),
            "frames": np.array([p.GetPath().pathString for p in self.frame_prims]), "frame_poses": np.array(self.frame_poses),
            "actions": np.array(self.actions), "action_names": np.array(self.action_names or []), "scores": np.array(self.scores),
            "objects": np.array(json.dumps(self.objects)), "events": np.array(json.dumps(self.events, ensure_ascii=False)), "hz": np.array(25.0),
        }
        for i, ((root, names, _), log) in enumerate(zip(self.articulations, self.joints)):
            out[f"joints/{i}/root"], out[f"joints/{i}/names"] = np.array(root), np.array(names)
            for key, rows in log.items():
                out[f"joints/{i}/{key}"] = np.array(rows)
        for i, ((_, prim), rows) in enumerate(zip(self.point_prims, self.points)):
            out[f"points/{i}/prim"], out[f"points/{i}/to_world"] = np.array(prim.GetPath().pathString), np.array(self.point_frames[i])
            if len({len(r) for r in rows}) == 1:
                out[f"points/{i}/values"] = np.array(rows)
            else:  # a liquid whose particle count changed: rows one after another, with their lengths
                out[f"points/{i}/values"], out[f"points/{i}/lengths"] = np.concatenate(rows), np.array([len(r) for r in rows])
        return out

    def save(self, states_path, scene_path):
        self._notice.Revoke()
        states_path, scene_path = Path(states_path), Path(scene_path)
        for path in (states_path, scene_path):
            path.parent.mkdir(parents=True, exist_ok=True)
        part = states_path.with_name(states_path.name + ".part")
        with open(part, "wb") as f:
            np.savez_compressed(f, **self.arrays())
        os.replace(part, states_path)
        part = scene_path.with_name("part." + scene_path.name)  # the extension names the format
        self.scene.Export(str(part))
        os.replace(part, scene_path)

    def abandon(self):
        self._notice.Revoke()
