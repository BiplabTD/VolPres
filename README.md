# VolPres: Automated Volume Preservation Rig for Maya

A Maya script to automatically create corrective "slider" joints that fix the collapsing "bow-tie/jelly" effect in elbows, knees, hips and other bending joints.



## Quick Start

1.  **Install:** Place the `VolPres.py` into your Maya scripts directory:
    ```
    C:\Users\<YourUser>\Documents\maya\<version>\scripts
    ```

2.  **Launch:** Run this Python code in Maya's Script Editor to open the UI:
    ```python
    import VolPres
    VolPres.VolumePreserveUI()
    ```

3.  **Setup & Configure:**
    *   Select your main bending joint (e.g., `L_elbow_JNT`).
    *   In the VolPres window, click **`<< Load Selected`**.
    *   Configure the **Primary Axis**, **Number of Chains**, and **Secondary Axis**.

4.  **Position Guides:**
    *   Click the **`1. Create Placement Guides`** button.
    *   Move the generated guide groups (e.g., `..._guide_GRP`) to position the corrective rig. **Do not move the individual locators inside them.**

5.  **Build & Skin:**
    *   Click the **`2. Build & Finalize Rig`** button.
    *   Select the new corrective joints (`..._JNT`).
    *   Add them as influences to your mesh (`Skin > Add Influence`).
    *   Paint skin weights to blend the effect.

## Features

-   **User-Friendly UI:** A simple, step-by-step interface for a fast workflow.
-   **Flexible Configuration:** Supports both 2-chain and 4-chain corrective setups.
-   **Interactive Placement:** Use guide locators to precisely position the rig before building.
-   **Automated Rig Construction:** Builds a clean, node-based slider mechanism with one click.
-   **Reduces Corrective Work:** Minimizes the need for corrective blendshapes or manual sculpting.
