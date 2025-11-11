import maya.cmds as mc
# It's generally good practice to import OpenMaya with an alias, though it's not used in this script.
# from maya.api import OpenMaya as om


def _build_single_slider_mechanism(start_joint, mid_joint, end_joint, prefix, start_pos_ws, mid_pos_ws, end_pos_ws,
                                   primary_axis):
    """
    Builds one corrective joint chain and its associated slider mechanism.

    This function creates the core logic for the volume preservation effect. It uses a series of nodes
    to calculate how a group should "slide" along the primary axis of a bone based on the angle
    of the bending joint.

    Args:
        start_joint (str): The name of the joint before the bending joint (e.g., the shoulder).
        mid_joint (str): The name of the main bending joint (e.g., the elbow).
        end_joint (str): The name of the joint after the bending joint (e.g., the wrist).
        prefix (str): A unique prefix for naming all new nodes and joints for this chain.
        start_pos_ws (list[float]): The world-space position for the new start joint.
        mid_pos_ws (list[float]): The world-space position for the new middle joint.
        end_pos_ws (list[float]): The world-space position for the new end joint.
        primary_axis (str): The primary axis of movement/sliding ('x', 'y', or 'z').
    
    Returns:
        tuple: A tuple containing:
            - list[str]: The names of the newly created [start, mid, end] corrective joints.
            - str: The name of the main group for this mechanism.
    """
    # --- 1. Create and Position Corrective Joints ---
    # Ensure a clean selection state.
    mc.select(cl=True)

    # Duplicate the source joints. 'parentOnly=True' ensures we get a clean joint without children.
    corr_start = mc.duplicate(start_joint, parentOnly=True, name="{}_start_JNT".format(prefix))[0]
    corr_mid = mc.duplicate(mid_joint, parentOnly=True, name="{}_mid_JNT".format(prefix))[0]
    corr_end = mc.duplicate(end_joint, parentOnly=True, name="{}_end_JNT".format(prefix))[0]

    # Move the duplicated joints to the positions defined by the user-placed guides.
    mc.xform(corr_start, worldSpace=True, translation=start_pos_ws)
    mc.xform(corr_mid, worldSpace=True, translation=mid_pos_ws)
    mc.xform(corr_end, worldSpace=True, translation=end_pos_ws)

    # Parent the joints into a standard hierarchy.
    mc.parent(corr_mid, corr_start)
    mc.parent(corr_end, corr_mid)

    # --- 2. Build the Rigging Hierarchy ---
    # This hierarchy is crucial. The main_grp follows the original skeleton.
    # The sub_main_grp is parented under it and will be the component that "slides" along an axis.
    main_grp = mc.group(empty=True, name="{}_GRP".format(prefix))
    mc.matchTransform(main_grp, corr_mid)  # Position the main group at the bending joint.

    # This is the group that will actually slide. Its translation will be driven by the node network.
    sub_main_grp = mc.group(empty=True, name="{}Pos_GRP".format(prefix))
    mc.matchTransform(sub_main_grp, corr_mid)

    mc.parent(sub_main_grp, main_grp)

    # --- 3. Create Locators to Extract Vector Information ---
    # These locators act as "probes" to get the vector from the start joint to the mid and end joints.
    # This is done to create a local coordinate system relative to the start joint.
    pos_extract_loc = mc.spaceLocator(name="{}_posExtract_LOC".format(prefix))[0]
    mc.matchTransform(pos_extract_loc, corr_mid)

    rot_extract_loc = mc.spaceLocator(name="{}_rotExtract_LOC".format(prefix))[0]
    mc.matchTransform(rot_extract_loc, corr_end)

    mc.parent(rot_extract_loc, pos_extract_loc)
    mc.parent(pos_extract_loc, main_grp)

    # Zero out the rotation of the end locator to get a clean vector.
    mc.setAttr(rot_extract_loc + ".rotate", 0, 0, 0)
    mc.setAttr("{}.visibility".format(pos_extract_loc), 0) # Hide the locators.

    # Constrain the locators to follow the original skeleton's movement.
    # We only care about translation, so skipRotate is used.
    # This setup measures the vectors between the original joints as they animate.
    mc.parentConstraint(start_joint, mid_joint, pos_extract_loc, mo=True, skipRotate=['x', 'y', 'z'])
    mc.parentConstraint(start_joint, mid_joint, rot_extract_loc, mo=True, skipRotate=['x', 'y', 'z'])

    # --- 4. Build the Node Network for the Slider Calculation ---
    # This is the mathematical core of the setup. It projects the vector from the start to the end joint
    # onto the vector from the start to the middle joint to find the "slide" distance.

    # Create the necessary utility nodes.
    # Vector Product node configured for Dot Product operation.
    pos_normal_dot = mc.createNode("vectorProduct", n="{}_posNormalDot_VPR".format(prefix))
    mc.setAttr(pos_normal_dot + ".operation", 1)  # Set to Dot Product.

    normal_dot = mc.createNode("vectorProduct", n="{}_normalDot_VPR".format(prefix))
    mc.setAttr(normal_dot + ".operation", 1)  # Set to Dot Product.

    # Multiply/Divide node configured for Division.
    intersection_div = mc.createNode("multiplyDivide", n="{}_intersection_DIV".format(prefix))
    mc.setAttr(intersection_div + ".operation", 2)  # Set to Divide.

    # Multiply/Divide node configured for Multiplication.
    distance_mult = mc.createNode("multiplyDivide", n="{}_distance_MULT".format(prefix))
    mc.setAttr(distance_mult + ".operation", 1) # Set to Multiply.

    # Get the correct attribute suffix ('X', 'Y', or 'Z') based on the primary axis.
    primary_axis_attr_suffix = primary_axis.upper()

    # --- 5. Connect Attributes to Drive the Calculation ---
    # Input 1: Vector from start joint to mid joint.
    mc.connectAttr(pos_extract_loc + ".translate", pos_normal_dot + ".input1")
    # Input 2: Vector from start joint to end joint.
    mc.connectAttr(rot_extract_loc + ".translate", pos_normal_dot + ".input2")

    # Input 1: The primary axis vector (e.g., [1, 0, 0] for X).
    mc.setAttr(normal_dot + ".input1" + primary_axis_attr_suffix, 1)
    # Input 2: The vector from the start joint to the end joint.
    mc.connectAttr(rot_extract_loc + ".translate", normal_dot + ".input2")

    # Divide the two dot products. This gives a scalar value representing the intersection point.
    mc.connectAttr(pos_normal_dot + ".output", intersection_div + ".input1")
    mc.connectAttr(normal_dot + ".output", intersection_div + ".input2")

    # Multiply the scalar result by the primary axis vector to get the final translation value.
    mc.connectAttr(intersection_div + ".output", distance_mult + ".input2")
    mc.setAttr(distance_mult + ".input1" + primary_axis_attr_suffix, 1)

    # --- 6. Finalize Connections and Constraints ---
    # Connect the final calculated translation to the sliding sub-group.
    mc.connectAttr(distance_mult + ".output", sub_main_grp + ".translate")

    # The corrective mid-joint should orient with the original mid-joint.
    mc.orientConstraint(mid_joint, corr_mid, maintainOffset=True)

    # The entire mechanism should follow the original start joint.
    mc.parentConstraint(start_joint, main_grp, mo=True)

    # Parent the corrective joint chain under the sliding group.
    mc.parent(corr_start, sub_main_grp)

    # Return the newly created joints and the top group of the mechanism.
    return [corr_start, corr_mid, corr_end], main_grp


class VolumePreserveUI:
    """
    A UI class to manage the creation of a volume preservation rig.
    It provides a step-by-step workflow:
    1. Select a joint and configure settings.
    2. Create guide locators.
    3. Position the guides.
    4. Build the final rig.
    """
    def __init__(self):
        """
        Initializes the UI window, defining its name, title, and layout with all the required controls.
        """
        self.window_name = "volumePreserveUI"
        self.window_title = "Volume Preservation Setup"
        self.guide_group = None  # A class attribute to store the name of the guide group.

        # Delete any existing instance of the UI to avoid duplicates.
        if mc.window(self.window_name, exists=True):
            mc.deleteUI(self.window_name, window=True)

        # Create the window and the main layout.
        self.window = mc.window(self.window_name, title=self.window_title, widthHeight=(380, 250))
        mc.columnLayout(adjustableColumn=True, rowSpacing=5, cal='left')

        # --- UI Elements ---
        # Field for the user to specify the main bending joint.
        self.joint_field = mc.textFieldButtonGrp(label="Bending Joint:", buttonLabel="<< Load Selected",
                                                 bc=self._load_selected)
        mc.separator(h=10, style='in')

        # Radio buttons to define the primary axis of rotation/sliding.
        self.primary_axis_grp = mc.radioButtonGrp(label="Primary Axis:", labelArray3=['X', 'Y', 'Z'],
                                                  numberOfRadioButtons=3, select=1, onCommand=self._update_ui_state)
        # Radio buttons to choose between 2 or 4 corrective joint chains.
        self.num_joints_grp = mc.radioButtonGrp(label="Number of Chains:", labelArray2=['2 Chains', '4 Chains'],
                                                numberOfRadioButtons=2, select=1, onCommand=self._update_ui_state)
        # Radio buttons to define the secondary axis (only used for the 2-chain setup).
        self.secondary_axis_grp = mc.radioButtonGrp(label="Secondary Axis:", labelArray3=['X', 'Y', 'Z'],
                                                    numberOfRadioButtons=3)

        mc.separator(h=10, style='in')

        # Main operational buttons.
        self.create_guides_button = mc.button(label="1. Create Placement Guides", height=30,
                                              command=self._create_guides_cmd)
        self.build_rig_button = mc.button(label="2. Build & Finalize Rig", height=40, command=self._build_rig_cmd,
                                          enable=False) # Disabled by default.
        self.reset_button = mc.button(label="Reset", height=25, command=self._reset_ui_cmd, enable=False)

        mc.setParent('..')
        self._update_ui_state() # Call once to set the initial state of the UI.
        mc.showWindow(self.window)

    def _load_selected(self, *args):
        """
        Callback function for the "<< Load Selected" button.
        It populates the joint text field with the first selected joint.
        """
        selection = mc.ls(selection=True, type='joint')
        if selection:
            mc.textFieldButtonGrp(self.joint_field, edit=True, text=selection[0])
        else:
            mc.warning("Please select a single joint.")

    def _update_ui_state(self, *args):
        """
        Updates the UI dynamically based on user selections.
        For example, it disables the secondary axis group if 4 chains are selected,
        and prevents the user from selecting the same primary and secondary axis.
        """
        num_joints_selection = mc.radioButtonGrp(self.num_joints_grp, q=True, select=True)
        primary_axis_selection = mc.radioButtonGrp(self.primary_axis_grp, q=True, select=True)
        is_two_chains = (num_joints_selection == 1)

        # The secondary axis is only relevant for a 2-chain setup.
        mc.radioButtonGrp(self.secondary_axis_grp, edit=True, enable=is_two_chains, visible=is_two_chains)

        # If using 2 chains, prevent the secondary axis from being the same as the primary.
        if is_two_chains:
            # Disable the radio button for the axis that is already selected as primary.
            mc.radioButtonGrp(self.secondary_axis_grp, e=True, enable1=(primary_axis_selection != 1))
            mc.radioButtonGrp(self.secondary_axis_grp, e=True, enable2=(primary_axis_selection != 2))
            mc.radioButtonGrp(self.secondary_axis_grp, e=True, enable3=(primary_axis_selection != 3))

            # If the user's choice creates a conflict, automatically switch the secondary axis.
            current_secondary = mc.radioButtonGrp(self.secondary_axis_grp, q=True, select=True)
            if current_secondary == primary_axis_selection:
                if primary_axis_selection == 1:
                    mc.radioButtonGrp(self.secondary_axis_grp, e=True, select=2) # If primary is X, default secondary to Y.
                else:
                    mc.radioButtonGrp(self.secondary_axis_grp, e=True, select=1) # Otherwise, default secondary to X.

    def _get_build_configs(self):
        """
        Gathers all settings from the UI and generates a list of configurations,
        one for each corrective chain to be built.

        Returns:
            list[tuple]: A list where each item is a tuple of (prefix, offset_vector).
        """
        main_joint = mc.textFieldButtonGrp(self.joint_field, q=True, text=True)
        # Create a base name for prefixes by stripping common suffixes.
        joint_base_name = main_joint
        if main_joint.endswith('_JNT'):
            joint_base_name = main_joint[:-4]

        # Get settings from radio buttons.
        primary_axis_index = mc.radioButtonGrp(self.primary_axis_grp, q=True, select=True)
        primary_axis = ['x', 'y', 'z'][primary_axis_index - 1]
        num_joints_selection = mc.radioButtonGrp(self.num_joints_grp, q=True, select=True)
        num_chains = 2 if num_joints_selection == 1 else 4

        # Determine the axes perpendicular to the primary axis.
        axes = ['x', 'y', 'z']
        axes.remove(primary_axis)

        build_configs = []
        if num_chains == 2:
            secondary_axis_index = mc.radioButtonGrp(self.secondary_axis_grp, q=True, select=True)
            secondary_axis = ['x', 'y', 'z'][secondary_axis_index - 1]

            # Create a vector for the positive direction along the secondary axis.
            offset_vector = [0, 0, 0]
            offset_vector[ord(secondary_axis) - ord('x')] = 1.0
            # Add configs for the positive and negative directions.
            build_configs.append(("{}_plus_{}".format(joint_base_name, secondary_axis.upper()), tuple(offset_vector)))
            build_configs.append(
                ("{}_minus_{}".format(joint_base_name, secondary_axis.upper()), tuple([-v for v in offset_vector])))
        else:  # 4 chains
            # For 4 chains, use both perpendicular axes.
            for axis in axes:
                offset_vector = [0, 0, 0]
                offset_vector[ord(axis) - ord('x')] = 1.0
                # Add configs for positive and negative directions for each axis.
                build_configs.append(("{}_plus_{}".format(joint_base_name, axis.upper()), tuple(offset_vector)))
                build_configs.append(
                    ("{}_minus_{}".format(joint_base_name, axis.upper()), tuple([-v for v in offset_vector])))
        return build_configs

    def _create_guides_cmd(self, *args):
        """
        Callback for the "Create Placement Guides" button.
        It generates locators for the user to position visually.
        """
        # Start by cleaning up any previous guides.
        self._reset_ui_cmd(print_instructions=False)

        # --- Validate Inputs ---
        main_joint = mc.textFieldButtonGrp(self.joint_field, q=True, text=True)
        if not mc.objExists(main_joint): mc.warning("Please specify a valid joint."); return

        parent_joint = mc.listRelatives(main_joint, parent=True, type='joint', fullPath=True)
        child_joint = mc.listRelatives(main_joint, children=True, type='joint', fullPath=True)
        if not parent_joint or not child_joint: mc.warning("Selected joint must have a parent and a child."); return
        parent_joint, child_joint = parent_joint[0], child_joint[0]

        # Get the configuration from the UI.
        build_configs = self._get_build_configs()
        if not build_configs: return

        # --- Create Guide Hierarchy ---
        self.guide_group = mc.group(empty=True, name="{}_placementGuides_GRP".format(main_joint))
        mc.matchTransform(self.guide_group, main_joint, pos=True, rot=True)

        # Loop through each configuration to create its guide setup.
        for prefix, offset in build_configs:
            chain_guide_grp = mc.group(empty=True, name="{}_guide_GRP".format(prefix), parent=self.guide_group)

            # Create three locators for the start, middle, and end of the chain.
            start_loc = mc.spaceLocator(name="{}_start_guide_LOC".format(prefix))[0]
            mid_loc = mc.spaceLocator(name="{}_mid_guide_LOC".format(prefix))[0]
            end_loc = mc.spaceLocator(name="{}_end_guide_LOC".format(prefix))[0]
            mc.parent([start_loc, mid_loc, end_loc], chain_guide_grp)

            # Temporarily constrain locators to the original joints to get their initial positions.
            mc.delete(mc.parentConstraint(parent_joint, start_loc, mo=False))
            mc.delete(mc.parentConstraint(main_joint, mid_loc, mo=False))
            mc.delete(mc.parentConstraint(child_joint, end_loc, mo=False))

            # Move the entire guide group by the calculated offset vector.
            # This is done in object space relative to the main bending joint.
            mc.move(offset[0], offset[1], offset[2], chain_guide_grp, r=True, os=True, wd=True)

            # --- Lock Attributes to Guide the User ---
            # Lock the translation axes that are not part of the offset.
            # This forces the user to only move the guide group along the intended axis.
            for axis in ['x', 'y', 'z']:
                is_free_axis = (offset[ord(axis) - ord('x')] != 0)
                mc.setAttr("{}.translate{}".format(chain_guide_grp, axis.upper()), lock=not is_free_axis)
            
            # Lock all other transforms to prevent accidental changes.
            for attr in ['rotateX', 'rotateY', 'rotateZ', 'scaleX', 'scaleY', 'scaleZ', 'visibility']:
                mc.setAttr("{}.{}".format(chain_guide_grp, attr), lock=True, keyable=False, channelBox=False)

        # Update the UI state for the next step.
        mc.button(self.create_guides_button, edit=True, enable=False)
        mc.button(self.build_rig_button, edit=True, enable=True)
        mc.button(self.reset_button, edit=True, enable=True)
        mc.select(self.guide_group)
        print("Placement guides created. Position them as desired, then click 'Build & Finalize Rig'.")

    def _build_rig_cmd(self, *args):
        """
        Callback for the "Build & Finalize Rig" button.
        It reads the positions of the guides and builds the final rig.
        """
        # --- Get Required Info ---
        main_joint = mc.textFieldButtonGrp(self.joint_field, q=True, text=True)
        parent_joint = mc.listRelatives(main_joint, parent=True, type='joint', fullPath=True)[0]
        child_joint = mc.listRelatives(main_joint, children=True, type='joint', fullPath=True)[0]

        build_configs = self._get_build_configs()
        primary_axis_index = mc.radioButtonGrp(self.primary_axis_grp, q=True, select=True)
        primary_axis = ['x', 'y', 'z'][primary_axis_index - 1]

        all_new_joints, all_main_groups = [], []
        # --- Build Each Corrective Chain ---
        for prefix, _ in build_configs:
            start_loc, mid_loc, end_loc = ["{}_{}_guide_LOC".format(prefix, p) for p in ["start", "mid", "end"]]
            if not all(mc.objExists(loc) for loc in [start_loc, mid_loc, end_loc]): continue

            # Query the final world-space positions from the user-placed locators.
            start_pos_ws = mc.xform(start_loc, q=True, ws=True, t=True)
            mid_pos_ws = mc.xform(mid_loc, q=True, ws=True, t=True)
            end_pos_ws = mc.xform(end_loc, q=True, ws=True, t=True)

            # Call the main build function with the gathered information.
            new_joint_chain, main_grp = _build_single_slider_mechanism(parent_joint, main_joint, child_joint, prefix,
                                                                       start_pos_ws, mid_pos_ws, end_pos_ws,
                                                                       primary_axis)
            all_new_joints.extend(new_joint_chain)
            all_main_groups.append(main_grp)

        # --- Finalize Hierarchy and Cleanup ---
        # Create a top-level group for all the mechanisms created for this joint.
        final_group_name = "{}_volumePreservation_GRP".format(main_joint)
        if not mc.objExists(final_group_name): mc.group(empty=True, name=final_group_name)
        mc.matchTransform(final_group_name, main_joint)

        for grp in all_main_groups: mc.parent(grp, final_group_name)

        # Create a master group for all volume preservation rigs in the scene, if it doesn't exist.
        master_group_name = "volPres_GRP"
        if not mc.objExists(master_group_name):
            mc.group(empty=True, name=master_group_name, world=True)

        mc.parent(final_group_name, master_group_name)

        # Delete the guides now that the rig is built.
        if self.guide_group and mc.objExists(self.guide_group):
            mc.delete(self.guide_group)
        self.guide_group = None
        
        # Reset the UI for the next use.
        self._reset_ui_cmd(print_instructions=False)

        print("--- Rig Setup Complete! ---")
        print(
            "Next Steps:\n1. Select all new corrective joints.\n2. Shift-select your mesh.\n3. Go to Skin > Add Influence.\n4. Paint weights.")

    def _reset_ui_cmd(self, print_instructions=True, *args):
        """
        Resets the UI to its initial state and deletes any guide locators from the scene.
        """
        # Clean up guide group if it exists.
        if self.guide_group and mc.objExists(self.guide_group):
            mc.delete(self.guide_group)
        self.guide_group = None

        # Re-enable and reset all UI elements to their default state.
        mc.textFieldButtonGrp(self.joint_field, edit=True, enable=True)
        mc.radioButtonGrp(self.primary_axis_grp, edit=True, enable=True)
        mc.radioButtonGrp(self.num_joints_grp, edit=True, enable=True)
        self._update_ui_state() # Ensure dependent controls are updated.
        mc.button(self.create_guides_button, edit=True, enable=True)
        mc.button(self.build_rig_button, edit=True, enable=False)
        mc.button(self.reset_button, edit=True, enable=False)
        if print_instructions: print("UI has been reset.")


# --- Run the UI ---
# This line creates an instance of the VolumePreserveUI class, which in turn builds and shows the window.
VolumePreserveUI()
