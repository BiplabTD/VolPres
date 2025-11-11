****VolPres****

This script for Autodesk Maya automates the creation of a "slider" mechanism to help preserve volume in a character's joints during bending, such as at the elbows and knees. It provides a user-friendly interface to generate a corrective joint rig that counteracts the collapsing "bow-tie" or "candy-wrapper" effect often seen in standard skinning.

**The Problem**

When a joint with a simple skin bind bends, the surrounding mesh loses volume. This script creates a set of corrective joints that slide along the bone to push the geometry out, maintaining a more realistic and fleshy appearance.

**How It Works**

The tool constructs a node-based "slider" system for each corrective joint chain. This system mathematically calculates the intersection point of a plane and a line, allowing a group to slide along a bone's primary axis. This movement is driven by the rotation of the main bending joint. The result is a smooth and automatic volume preservation effect.

The process is broken down into two main steps via the UI:

**Create Placement Guides:** This generates locator guides that are positioned relative to the selected joint and its parent and child. These guides can be manually adjusted to define the exact placement of the corrective joint chains.

**Build & Finalize Rig:** Based on the positions of the guides, this function builds the final rig, including the joints and the underlying node network that drives their sliding motion.

**Key Features**

**User-Friendly UI:** A simple interface guides the user through the process.

**Flexible Configuration:** Supports the creation of either two or four corrective joint chains.

**Customizable Axes:** Allows the user to define the primary bending axis.

**Interactive Guide Placement:** Provides locators for precise control over the final position of the corrective joints.

**Automated Rig Construction:** Builds the entire node-based slider mechanism and joint hierarchy with a single click.

**How to Use**

**Installation:** First place the VolPres folder in:

**C:\Users\Documents\maya\version(2017+)\scripts**

Then run the following script into the Maya Script Editor:

**from importlib import reload**

**import VolPres**



**reload(VolPresv)**

**VolPresv.VolumePreserveUI()**


**Load the Bending Joint:** In the "Volume Preservation Setup" window, select the main joint you want to add volume preservation to (e.g., the elbow or knee joint) and click the << Load Selected button. This joint must have a single parent and a single child joint.

**Configure the Rig:**

  **Primary Axis:** Select the axis that the joint primarily rotates along (e.g., the 'X' axis for an elbow that bends forward).
  
  **Number of Chains:** Choose between creating two or four corrective joint chains. Two chains are typically sufficient for simple joints, while four provide more control for complex areas.
  
  **Secondary Axis (for 2 Chains):** If you choose two chains, you will also need to specify a secondary axis to determine the direction of the corrective joints (e.g., 'Y' to place them above and below the main joint).
  
**Create Guides:** Click the 1. Create Placement Guides button. This will generate a group of locators in the viewport.

**Position the Guides:** Move the guide groups (e.g., L_elbow_plus_Y_guide_GRP) to position the locators where you want the corrective joints to be placed. Only move the guide groups, not the individual locators inside them.
**Build the Rig:** Once you are happy with the guide positions, click the 2. Build & Finalize Rig button. The script will then create the corrective joints and all the necessary nodes.

**Final Steps (Manual):**
The script will print the next steps in the script editor. You will need to select the newly created joints (e.g., L_elbow_plus_Y_start_JNT, L_elbow_plus_Y_mid_JNT, etc.).
Shift-select your character's mesh.
Go to Skin > Add Influence in Maya's Rigging menu.
You can now paint skin weights for these new joints to control how they influence the mesh and preserve volume.
