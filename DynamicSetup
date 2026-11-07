import maya.cmds as cmds
import maya.mel as mel
import traceback


class DynamicRigUI(object):
    def __init__(self):
        self.window_name = "DynamicSetupUI"
        self.build_ui()

    def build_ui(self):
        if cmds.window(self.window_name, exists=True):
            cmds.deleteUI(self.window_name)

        self.window = cmds.window(self.window_name, title="Dynamic Setup", widthHeight=(360, 260))
        cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=('both', 10))

        cmds.text(label="Dynamic Rig Setup", font="boldLabelFont", align="center", h=30)

        # Checkbox for toggling modes
        self.use_existing_cb = cmds.checkBox(label="Use Existing IK Spline Curve", value=False,
                                             changeCommand=self.toggle_mode)

        cmds.separator(h=5, style='in')

        # Existing Curve Field (Disabled by default)
        self.ik_curve_tf = cmds.textFieldButtonGrp(label='Existing Curve: ', buttonLabel='Load Selected',
                                                   columnWidth3=(85, 180, 80), enable=False,
                                                   buttonCommand=lambda: self.load_selection(self.ik_curve_tf))

        cmds.separator(h=5, style='in')

        # Input Fields (Enabled by default)
        self.root_tf = cmds.textFieldButtonGrp(label='Root Joint: ', buttonLabel='Load Selected',
                                               columnWidth3=(85, 180, 80), enable=True,
                                               buttonCommand=lambda: self.load_selection(self.root_tf))

        self.end_tf = cmds.textFieldButtonGrp(label='End Joint: ', buttonLabel='Load Selected',
                                              columnWidth3=(85, 180, 80), enable=True,
                                              buttonCommand=lambda: self.load_selection(self.end_tf))

        cmds.separator(h=5, style='none')

        # Control Field (Always Enabled)
        self.ctrl_tf = cmds.textFieldButtonGrp(label='Control: ', buttonLabel='Load Selected',
                                               columnWidth3=(85, 180, 80),
                                               buttonCommand=lambda: self.load_selection(self.ctrl_tf))

        cmds.separator(h=10, style='in')

        # Execute Button
        cmds.button(label="Create Dynamic Simulation", height=40, backgroundColor=(0.2, 0.6, 0.3),
                    command=self.apply_dynamics)

        cmds.showWindow(self.window)

    def toggle_mode(self, *args):
        state = cmds.checkBox(self.use_existing_cb, query=True, value=True)
        cmds.textFieldButtonGrp(self.ik_curve_tf, edit=True, enable=state)
        cmds.textFieldButtonGrp(self.root_tf, edit=True, enable=not state)
        cmds.textFieldButtonGrp(self.end_tf, edit=True, enable=not state)

    def load_selection(self, text_field):
        sel = cmds.ls(selection=True)
        if sel:
            cmds.textFieldButtonGrp(text_field, edit=True, text=sel[0])
        else:
            cmds.warning("Nothing selected.")

    def get_joint_chain(self, start_joint, end_joint):
        chain = [end_joint]
        current = end_joint
        while current != start_joint:
            parent = cmds.listRelatives(current, parent=True, type='joint')
            if not parent:
                cmds.error("End joint is not a child of the Root joint.")
                return []
            current = parent[0]
            chain.append(current)
        chain.reverse()
        return chain

    def apply_dynamics(self, *args):
        try:
            use_existing = cmds.checkBox(self.use_existing_cb, query=True, value=True)
            ctrl = cmds.textFieldButtonGrp(self.ctrl_tf, query=True, text=True)

            if not cmds.objExists(ctrl):
                cmds.error("Please ensure the Control object is correctly loaded and exists.")
                return

            ik_curve = ""
            prefix = ""

            # --- BRANCH 1: Existing IK Curve ---
            if use_existing:
                ik_curve = cmds.textFieldButtonGrp(self.ik_curve_tf, query=True, text=True)
                if not cmds.objExists(ik_curve):
                    cmds.error("Existing IK Curve not found. Please load a valid curve.")
                    return
                prefix = ik_curve.split("|")[-1].replace("_crv", "").replace("_curve", "").replace("_ik", "").replace(
                    "Curve", "")
                if not prefix: prefix = "dyn"

            # --- BRANCH 2: Create New IK Curve & Handle ---
            else:
                root_jnt = cmds.textFieldButtonGrp(self.root_tf, query=True, text=True)
                end_jnt = cmds.textFieldButtonGrp(self.end_tf, query=True, text=True)

                if not cmds.objExists(root_jnt) or not cmds.objExists(end_jnt):
                    cmds.error("Please ensure Root Joint and End Joint are correctly loaded.")
                    return

                joints = self.get_joint_chain(root_jnt, end_jnt)
                if len(joints) < 2:
                    cmds.error("You need at least 2 joints to create an IK Spline.")
                    return

                prefix = root_jnt.replace("_jnt", "").replace("_JNT", "")
                pos = [cmds.xform(j, q=True, ws=True, t=True) for j in joints]

                ik_curve = cmds.curve(d=min(3, len(pos) - 1), ep=pos, n=prefix + "_ik_curve")
                cmds.ikHandle(sj=root_jnt, ee=end_jnt, c=ik_curve, ccv=False, sol='ikSplineSolver',
                              n=prefix + "_ikHandle")

            # --- COMMON DYNAMICS SETUP ---
            base_curve = cmds.duplicate(ik_curve, n=prefix + "_base_dyn_curve")[0]

            # SURGICAL SCRUB: Delete only non-curve children & hidden history shapes
            children = cmds.listRelatives(base_curve, children=True, fullPath=True) or []
            for child in children:
                if cmds.nodeType(child) != "nurbsCurve":
                    cmds.delete(child)

            shapes = cmds.listRelatives(base_curve, shapes=True, fullPath=True) or []
            for shape in shapes:
                if cmds.getAttr(shape + ".intermediateObject"):
                    cmds.delete(shape)

            # Make Dynamic
            cmds.select(base_curve, replace=True)
            mel.eval('makeCurvesDynamic 2 { "0", "0", "1", "1", "0"}')

            # --- BULLETPROOF NODE FETCHING ---
            base_shape = cmds.listRelatives(base_curve, shapes=True)[0]

            # 1. Find Follicle
            follicle_nodes = cmds.listConnections(base_shape, type="follicle") or cmds.listConnections(base_curve,
                                                                                                       type="follicle")
            if not follicle_nodes:
                cmds.error("Dynamic Engine Failure: Could not find generated Follicle.")
                return

            follicle_node = follicle_nodes[0]
            if cmds.nodeType(follicle_node) == "follicle":
                follicle_shape = follicle_node
                follicle_trans = cmds.listRelatives(follicle_shape, parent=True)[0]
            else:
                follicle_trans = follicle_node
                follicle_shape = cmds.listRelatives(follicle_trans, shapes=True)[0]

            # Cache the original parent group Maya created to clean up later
            orig_follicle_grp = cmds.listRelatives(follicle_trans, parent=True)

            follicle_trans = cmds.rename(follicle_trans, prefix + "_follicle")
            follicle_shape = cmds.listRelatives(follicle_trans, shapes=True)[0]

            # 2. Find Hair System
            hair_sys_nodes = cmds.listConnections(follicle_shape + ".outHair", type="hairSystem")
            if not hair_sys_nodes:
                cmds.error("Dynamic Engine Failure: Could not find generated Hair System.")
                return
            hair_sys = hair_sys_nodes[0]
            if cmds.nodeType(hair_sys) != "hairSystem":
                hair_sys = cmds.listRelatives(hair_sys, shapes=True)[0]

            # 3. Find Output Curve
            out_curves = cmds.listConnections(follicle_shape + ".outCurve", type="nurbsCurve")
            if not out_curves:
                cmds.error("Dynamic Engine Failure: Could not find Output Curve.")
                return

            out_curve_node = out_curves[0]
            if cmds.nodeType(out_curve_node) == "nurbsCurve":
                out_curve_trans = cmds.listRelatives(out_curve_node, parent=True)[0]
            else:
                out_curve_trans = out_curve_node

            # Cache the original parent group Maya created to clean up later
            orig_outcurve_grp = cmds.listRelatives(out_curve_trans, parent=True)

            out_curve_trans = cmds.rename(out_curve_trans, prefix + "_dyn_out_curve")

            # --- SETTINGS & RIGGING ---

            # Set point lock dynamically to map to 'Base' correctly
            cmds.setAttr(follicle_shape + ".pointLock", lock=False)
            enums = cmds.attributeQuery('pointLock', node=follicle_shape, listEnum=True)
            base_idx = 1
            if enums:
                enum_list = [e.strip().lower() for e in enums[0].split(':')]
                if 'base' in enum_list:
                    base_idx = enum_list.index('base')
            cmds.setAttr(follicle_shape + ".pointLock", base_idx)

            # Apply Blendshape
            bs = cmds.blendShape(out_curve_trans, ik_curve, n=prefix + "_dyn_bs", frontOfChain=True)[0]
            cmds.setAttr(bs + "." + out_curve_trans, 1.0)

            # Parent drivers to control
            cmds.parent(base_curve, ctrl)
            cmds.parent(follicle_trans, ctrl)

            # Organize Outliner
            sys_grp = cmds.group(empty=True, n=prefix + "_dyn_system_grp")
            cmds.parent(out_curve_trans, sys_grp)

            if not use_existing:
                cmds.parent(ik_curve, sys_grp)
                cmds.parent(prefix + "_ikHandle", sys_grp)

            cmds.setAttr(sys_grp + ".visibility", 0)

            # --- CLEANUP EMPTY MAYA GROUPS ---
            if orig_follicle_grp and cmds.objExists(orig_follicle_grp[0]):
                if not cmds.listRelatives(orig_follicle_grp[0], children=True):
                    cmds.delete(orig_follicle_grp[0])

            if orig_outcurve_grp and cmds.objExists(orig_outcurve_grp[0]):
                if not cmds.listRelatives(orig_outcurve_grp[0], children=True):
                    cmds.delete(orig_outcurve_grp[0])

            # --- CONTROL ATTRIBUTES ---

            # Spacer
            if not cmds.attributeQuery("Dynamic_Settings", node=ctrl, exists=True):
                cmds.addAttr(ctrl, ln="Dynamic_Settings", at="enum", en="-------:", k=True)
                cmds.setAttr(ctrl + ".Dynamic_Settings", lock=True)
            else:
                pass

            # Enable Toggle
            if not cmds.attributeQuery("enableDynamics", node=ctrl, exists=True):
                cmds.addAttr(ctrl, ln="enableDynamics", at="long", min=0, max=1, dv=1, k=True)
            else:
                pass

            md_node = cmds.createNode("multiplyDivide", n=prefix + "_enable_md")
            cmds.setAttr(md_node + ".input2X", 2)
            cmds.connectAttr(ctrl + ".enableDynamics", md_node + ".input1X", force=True)
            cmds.connectAttr(md_node + ".outputX", hair_sys + ".simulationMethod", force=True)

            # Parameters
            if not cmds.attributeQuery("startCurveAttract", node=ctrl, exists=True):
                cmds.addAttr(ctrl, ln="startCurveAttract", at="double", min=0, max=1, dv=0.1, k=True)
            else:
                pass
            cmds.connectAttr(ctrl + ".startCurveAttract", hair_sys + ".startCurveAttract", force=True)

            if not cmds.attributeQuery("drag", node=ctrl, exists=True):
                cmds.addAttr(ctrl, ln="drag", at="double", min=0, max=1, dv=0.05, k=True)
            else:
                pass
            cmds.connectAttr(ctrl + ".drag", hair_sys + ".drag", force=True)

            if not cmds.attributeQuery("turbulence", node=ctrl, exists=True):
                cmds.addAttr(ctrl, ln="turbulence", at="double", min=0, max=5, dv=0.0, k=True)
            else:
                pass
            cmds.connectAttr(ctrl + ".turbulence", hair_sys + ".turbulenceStrength", force=True)

            cmds.select(ctrl)
            print("Success! Dynamics setup complete, outliner cleaned, and wired to {}.".format(ctrl))

        except Exception as e:
            cmds.error("Dynamic Setup Failed: {}\nCheck Script Editor for details.".format(e))
            print(traceback.format_exc())


# Run the UI
DynamicRigUI()
