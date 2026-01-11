# Glass degradation dataset



---

# Glass Degradation Dataset

## Overview

This repository contains a dataset of images depicting surface degradation on glass objects. The dataset is organized into training and testing sets, each further divided based on the level of degradation and acquisition type. For each image, there is an associated JSON file containing metadata.

## Contents

The dataset is organized as follows:

- **training**: Contains images for training machine learning models.
  - **new_acquisitions**: Images acquired from recent acquisitions.
    - **low_degradation**: Images with low levels of degradation.
      - **degradation_index_0_to_25**: Images with a degradation index ranging from 0 to 25.
        - _(Each image has an associated JSON file containing metadata)_
      - **degradation_index_26_to_50**: Images with a degradation index ranging from 26 to 50.
        - _(Each image has an associated JSON file containing metadata)_
    - **high_degradation**: Images with high levels of degradation.
      - **degradation_index_50_to_75**: Images with a degradation index ranging from 50 to 75.
        - _(Each image has an associated JSON file containing metadata)_
      - **degradation_index_76_to_100**: Images with a degradation index ranging from 76 to 100.
        - _(Each image has an associated JSON file containing metadata)_
  - **time_series**: Images acquired over time to capture degradation progression.
    - _(Same structure as new_acquisitions)_
  
- **testing**: Contains images for testing the trained models.
  - _(Same structure as training)_

## Metadata Format

For each image, there is an associated JSON file containing the following metadata:

- `microscope_type`: Type of microscope used for image acquisition.
- `zoom_level`: Zoom level of the microscope.
- `focus`: Focus level of the image.
- `lights`: Array containing metadata for each light source used for illumination.
  - `position`: Position of the light source.
  - `light_type`: type of the light source.
  - `rotation`: Rotation of the light source.
  - `color`: Color of the light source.
  - `temperature`: Temperature of the light source.
  - `intensity`: Intensity of the light source.
- `3Dobject_model_url`: URL to the 3D object model associated with the glass object.
- `object_transform`: Transformations applied to the object in the image.
  - `position`: Position of the object.
  - `rotation`: Rotation of the object.
  - `scale`: Scale of the object.

## Usage

Researchers and developers are welcome to use this dataset for non-commercial research purposes. Please adhere to the guidelines outlined in the [License](#license) section.



## Add your files

- [ ] [Create](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#create-a-file) or [upload](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#upload-a-file) files
- [ ] [Add files using the command line](https://docs.gitlab.com/ee/gitlab-basics/add-file.html#add-a-file-using-the-command-line) or push an existing Git repository with the following command:

```
cd existing_repo
git remote add origin https://gitlab.com/adolfoweb/glass-degradation-dataset.git
git branch -M main
git push -uf origin main
```

## License

This dataset is provided under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-nc-sa/4.0/). See the [LICENSE](LICENSE) file for more information.

---