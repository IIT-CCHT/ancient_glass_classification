# AI-Based Detection and Quantification of Crizzling in Historical Glass: A U-Net Approach for Preventive Conservation

## Authors

Adolfo Zilli<sup>1</sup>, Roberta Zanini<sup>1</sup>, Loic Beltran<sup>2</sup>, Arianna Traviglia<sup>1</sup>

## Affiliations

<sup>1</sup> Center for Cultural Heritage Technology (CCHT), Istituto Italiano di Tecnologia (IIT), Venice, Italy

<sup>2</sup> ENS Paris-Saclay, Universit&eacute; Paris-Saclay, France

---

## Abstract

Crizzling, a progressive network of micro-cracks in historical glass, poses a significant threat to the long-term preservation of glass artefacts in museum collections worldwide. Despite its importance, no automated tools currently exist for the systematic detection and quantification of this deterioration phenomenon. This paper presents the development of an AI-based cracking detector that integrates precision engineering, synthetic data generation, and deep learning to assist conservators in identifying early damage indicators and formulating preventive conservation strategies. A custom precision positioning system was designed and 3D-printed to ensure reproducible microscopic imaging of glass samples over time. A synthetic dataset was generated using DALL-E inpainting to augment limited real-world training data. A line detection algorithm based on Scharr filters achieved 99.6% reliability in distinguishing crizzling from other glass features. A U-Net convolutional neural network was trained for semantic segmentation of crack patterns, enabling the generation of crack probability heatmaps. The system was validated through artificial aging experiments on potash-lime glass replicas, demonstrating its ability to track progressive deterioration with measured crizzling increases from 4.21% to 4.56% over two months. This work represents the first automated tool of its kind globally and has implications for energy-efficient climate management in museums, risk-group identification in glass collections, and advancing the scientific understanding of glass cracking processes.

**Keywords:** crizzling, glass deterioration, deep learning, U-Net, image segmentation, preventive conservation, cultural heritage, artificial aging

---

## 1. Introduction

The preservation of historical glass artefacts is a critical challenge in cultural heritage conservation. Among the various forms of glass deterioration, crizzling -- a progressive formation of a network of fine cracks on the glass surface -- is one of the most insidious, as it develops gradually and can lead to the complete disintegration of the object if left unmonitored (Koob, 2006). Crizzling is primarily caused by an imbalance in the glass composition, particularly in potash-lime and soda-lime glasses with insufficient stabilising oxides, combined with fluctuating environmental conditions of relative humidity and temperature (Kunicki-Goldfinger et al., 2009).

Currently, the assessment of crizzling relies almost exclusively on manual visual inspection by trained conservators, a process that is inherently subjective, time-consuming, and difficult to standardise across institutions. The lack of quantitative tools for monitoring crack progression limits the ability to implement evidence-based preventive conservation strategies and to evaluate the effectiveness of environmental control measures.

Recent advances in artificial intelligence (AI) and computer vision have opened new possibilities for automated damage detection in cultural heritage applications. Deep learning architectures, particularly convolutional neural networks (CNNs), have demonstrated remarkable performance in image classification and segmentation tasks across diverse domains, including medical imaging (Ronneberger et al., 2015), materials science, and remote sensing. However, their application to the specific problem of crizzling detection in historical glass remains largely unexplored.

This paper presents the development of an integrated system for the automated detection and quantification of crizzling, developed within the framework of the GoGreen project (EU Grant Agreement No. 101060768). The system combines: (i) a custom-designed precision positioning system for reproducible microscopic imaging; (ii) a synthetic dataset generation pipeline using generative AI; (iii) an advanced line detection algorithm for crack identification; (iv) a U-Net deep learning model for semantic segmentation of crack patterns; and (v) a crack probability heatmap generation system for quantitative assessment. The system was validated through artificial aging experiments on glass replicas, demonstrating its potential for real-world conservation applications.

## 2. Research Aim

This study aims to develop and validate an AI-based tool for the automated detection and quantification of crizzling in glass artefacts, providing conservators with an objective, reproducible, and quantitative method for monitoring glass deterioration over time. Specifically, the research seeks to: (1) design a precision imaging system ensuring spatial reproducibility for longitudinal monitoring; (2) create a robust training dataset combining real and synthetic microscopic images; (3) develop and evaluate a deep learning model capable of segmenting crack patterns with high accuracy; and (4) demonstrate the system's applicability to real-world conservation scenarios through artificial aging experiments on glass replicas of known composition.

## 3. Materials and Methods

### 3.1 Precision Positioning System

A custom precision positioning system was developed to ensure consistent alignment and reproducible imaging of glass samples under an optical microscope (Figure 1). The system components were designed using 3D scans and virtual reality software to digitally reconstruct the microscope stage geometry. The components were manufactured using Selective Laser Sintering (SLS) 3D printing technology to achieve the required dimensional accuracy.

The system integrates two digital callipers mounted along orthogonal axes, enabling precise and repeatable positioning of the sample with sub-millimetre accuracy. This setup was essential for monitoring changes in the same sample areas across multiple imaging sessions, particularly during artificial aging experiments where temporal comparisons of identical regions are required.

![Figure 1a. Precision positioning system mounted on the optical microscope, showing the 3D-printed components and integrated digital callipers for biaxial positioning.](figures/fig1a_precision_positioning_system.jpg)

![Figure 1b. Detail of the precision positioning system showing the dual-calliper configuration for orthogonal axis control and the glass sample holder.](figures/fig1b_precision_positioning_system.jpg)

*Figure 1. Precision positioning system. (a) System mounted on the optical microscope with 3D-printed SLS components and integrated digital callipers. (b) Detail showing the dual-calliper configuration for biaxial positioning and the glass sample holder.*

### 3.2 Synthetic Dataset Generation

Training deep learning models requires large, diverse datasets. Given the limited availability of annotated microscopic images of crizzled glass, a synthetic dataset generation pipeline was developed to augment the training data (Figure 2).

**Synthetic image creation** was performed using DALL-E generative models and inpainting techniques. A custom Python script utilising the DALL-E SDK was developed that takes as input a composite image in which approximately one-fifth of the total area is occupied by two real microscopic images placed in opposite corners. The generative model then fills the remaining area with synthetic content that is visually consistent with the real images, producing seamless compositions that preserve the characteristic features of crizzling patterns.

**Data augmentation** transformations -- including rotation, flipping, and scaling -- were applied to further increase dataset diversity and mitigate overfitting during model training.

This combined approach of generative synthesis and augmentation enabled the creation of a sufficiently large and varied training corpus. The generated images were used for training both a binary classification model using CNNs (to differentiate crizzled from non-crizzled glass) and the U-Net segmentation model.

![Figure 2a. Synthetic image generation using DALL-E inpainting for crizzled glass. Blue-bordered regions indicate real microscopic images; the remaining area was generated by the AI model.](figures/fig2a_synthetic_image_generation_crizzling.png)

![Figure 2b. Synthetic image generation for non-crizzled glass. The same inpainting approach was applied to generate training images of glass without crizzling patterns.](figures/fig2b_synthetic_image_generation_no_crizzling.png)

*Figure 2. Synthetic image generation using DALL-E inpainting. (a) Crizzled glass: real microscopic images (blue-bordered) placed in opposite corners, with AI-generated content filling the remaining area. (b) Non-crizzled glass: the same approach applied to pristine glass surfaces.*

### 3.3 Line Detection Algorithm

A dedicated line detection algorithm was developed for the automated identification of crizzling patterns in microscopic images. Rather than simply counting lines, this algorithm analyses the intersections of detected lines, which proved to be a more robust indicator of crizzling severity. The processing pipeline includes:

1. **Brightness normalisation** to compensate for inconsistent lighting conditions across imaging sessions.
2. **Edge detection** using Scharr filters, which were found to outperform both Sobel and Canny operators for this specific application due to their superior response to fine, closely-spaced crack patterns.
3. **Parameter fine-tuning** to differentiate between genuine cracks and superficial imperfections such as dirt, bubbles, and glass deformations.

The algorithm produces a sorted table of all images in the dataset, ranked by the number of detected line intersections, facilitating human supervision and quality control. A general reliability index was established to quantify the algorithm's performance across the entire dataset:

$$\text{Reliability Index} = 1 - \frac{N_{\text{wrong}}}{N_{\text{total}}}$$

where $N_{\text{wrong}}$ is the number of images without crizzling that appear in the crizzling-positive portion of the sorted table after ranking. The algorithm achieved a **99.6% reliability index** in distinguishing crizzling from other glass features.

![Figure 3. Line intersection detection results showing original microscopic images (left) with detected lines (red) and their intersections (green). Higher intersection counts correspond to more severe crizzling.](figures/fig3_line_intersections_detection.png)

*Figure 3. Line intersection detection results. Original microscopic images (left) paired with detected lines (red) and their intersections (green dots). Higher intersection counts correlate with greater crizzling severity.*

### 3.4 U-Net Model Architecture and Training

The U-Net architecture (Ronneberger et al., 2015) was employed for semantic segmentation of crizzling patterns. The model uses a symmetrical encoder-decoder structure: the encoder downsamples the input image through successive convolutional and pooling layers to capture contextual information at multiple scales, while the decoder upsamples the learned representation to produce a pixel-wise segmentation mask. Skip connections between corresponding encoder and decoder layers preserve fine spatial details that would otherwise be lost during downsampling.

#### 3.4.1 Segmentation Mask Creation

Accurate segmentation masks were required as ground truth for U-Net training. These binary masks highlight cracked areas in white against a black background (Figure 4). An automated mask generation pipeline was developed using the line detection algorithm described in Section 3.3, combining multiple image processing techniques including edge detection, morphological operations, and thresholding.

![Figure 4. Automatic mask creation combining multiple image processing techniques. The interface shows original images alongside their generated binary masks, with adjustable parameters for fine-tuning the detection sensitivity.](figures/fig4_automatic_mask_creation.png)

*Figure 4. Automatic mask creation interface combining multiple image processing techniques. Original microscopic images (left columns) are paired with their generated binary segmentation masks (right columns). Adjustable parameters (right panel) allow fine-tuning of the detection pipeline.*

#### 3.4.2 Manual Mask Refinement

Despite the automation, many masks required manual adjustments to accurately reflect the actual crizzling patterns. A user-friendly software tool was developed to enable manual refinement of masks using a touchscreen interface (Figure 5), allowing conservators and researchers to draw and erase pixels directly on the mask images. This human-in-the-loop approach ensured high-quality ground truth annotations while significantly reducing the time required compared to fully manual mask creation.

![Figure 5. Touchscreen interface for manual mask refinement, allowing pixel-level drawing and erasing on segmentation masks.](figures/fig5_touchscreen_mask_interface.jpg)

*Figure 5. Touchscreen interface for manual mask refinement. The tool enables pixel-level editing of segmentation masks, combining automated detection with human expertise for accurate ground truth generation.*

#### 3.4.3 Model Training and Evaluation

The U-Net was trained to minimise the discrepancy between predicted and ground truth segmentation masks. Training employed data augmentation and early stopping to prevent overfitting. Model performance was evaluated using Intersection over Union (IoU) and accuracy metrics, with training loss and validation loss monitored throughout the process.

Two model iterations were developed:

**Table 1.** Comparison of U-Net model versions.

| Model | Training Images | Early Stopping Epoch | Train Loss | Val Loss | Train/Val Loss Discrepancy |
|-------|:-:|:-:|:-:|:-:|:-:|
| U-Net Crizzling 1.0 | 1,223 | 60 | 0.083 | 0.11 | 34% |
| U-Net Crizzling 2.0 | 1,551 | 50 | 0.10 | 0.13 | 28% |

The U-Net Crizzling 2.0 model showed improved generalisation, with the discrepancy between training and validation loss reduced from 34% to 28%. The earlier triggering of early stopping (epoch 50 vs. 60) suggests faster convergence enabled by the expanded dataset. The addition of 328 new images with manually refined masks contributed to improved model robustness.

### 3.5 Crack Probability Heatmap Generation

The trained U-Net model was integrated into a crack probability heatmap generation system designed for practical conservation use. A heatmap visually represents the probability of cracks appearing across an image by mapping model predictions to a colour scale.

The system employs a **sliding window method**: a fixed-size window (256 x 256 pixels) traverses the image in defined steps (stride). At each position, the U-Net model predicts the probability of each pixel belonging to a crack. Where windows overlap, predictions are averaged, producing smooth probability maps that reduce edge artefacts and improve spatial continuity.

### 3.6 Crizzling Quantification Software

A dedicated software tool was developed for localised crizzling quantification using the U-Net Crizzling 2.0 model. The workflow operates as follows:

1. The user loads a microscopic image and selects specific areas for examination.
2. The system validates the selection size to ensure analytical relevance.
3. The selected area is processed independently, generating a heatmap overlay and a numerical crizzling percentage.
4. As multiple areas are analysed, the system computes a cumulative average, providing an overall assessment of the deterioration level.

This area-based approach serves three purposes: (i) optimising computational time by avoiding full-image processing; (ii) focusing analysis on relevant regions while excluding borders and empty spaces; and (iii) enhancing precision through localised assessment. The software was also designed to handle variations in lighting conditions and camera positioning between imaging sessions.

### 3.7 Artificial Aging Experiments

#### 3.7.1 Glass Replica Preparation

Glass replicas were prepared by the Stazione Sperimentale del Vetro (SSV) in Murano, Venice, an internationally recognised research centre for glass science. The replicas were formulated with a potash-lime composition designed to be susceptible to crizzling (Table 2).

**Table 2.** Glass replica composition.

| Oxide | Weight Percentage (wt%) |
|-------|:-:|
| SiO<sub>2</sub> | 55 |
| K<sub>2</sub>O | 36 |
| CaO | 5 |
| PbO | 3 |
| Al<sub>2</sub>O<sub>3</sub> | 1 |

The raw materials were placed in an aluminium crucible at room temperature. The furnace temperature was raised to 800 &deg;C over three hours and maintained for twelve hours to facilitate CO<sub>2</sub> removal before the melting process. The temperature was then increased to 1350 &deg;C and held for two hours to ensure complete homogenisation of the melt.

#### 3.7.2 Aging Protocol

The artificial aging protocol was designed to induce crizzling within a timeframe compatible with systematic monitoring. A cyclic protocol alternating between dry and humid phases was implemented, with each phase lasting seven days. This cycle length was chosen to better replicate the environmental stresses that contribute to crizzling in real-world conditions, replacing earlier shorter cycles that proved insufficient.

Microscopic images were captured twice weekly to document the evolution of cracks and other surface features.

### 3.8 Temporal Monitoring Tools

Two dedicated software tools were developed for temporal analysis of glass deterioration:

**Positioning Tool:** Enables users to superimpose previous images onto current observations with adjustable transparency, ensuring consistent spatial comparisons across imaging sessions (Figure 6).

![Figure 6. Positioning tool interface showing image superimposition with adjustable opacity for temporal comparison of the same glass area.](figures/fig10_positioning_tool.png)

*Figure 6. Positioning tool interface enabling image superimposition with adjustable opacity for temporal comparison of the same glass area across imaging sessions.*

**Temporal Visualisation Tool:** Provides two viewing modes for time-series analysis (Figure 7): (i) a grid view with configurable images per row and synchronised zoom capability, allowing detailed examination of specific features across all time points simultaneously; and (ii) a sequence animator with adjustable frame duration, crossfade controls, and frame-seeking functionality for visualising the temporal evolution of crack patterns.

![Figure 7. Temporal Visualisation Tool in Sequence Display mode showing six glass samples under artificial aging, with thumbnail time series on the left and enlarged grid view on the right.](figures/fig11_temporal_visualization_tool.png)

*Figure 7. Temporal Visualisation Tool in Sequence Display mode. Left panel: thumbnail time series for six glass samples (labelled 1-5, with corresponding back-illuminated views 1b-5b). Right panel: enlarged grid view with synchronised zoom for detailed temporal comparison.*

## 4. Results and Discussion

### 4.1 Line Detection Performance

The line detection algorithm based on Scharr filters achieved a reliability index of 99.6% across the full dataset, demonstrating near-perfect discrimination between crizzled and non-crizzled glass images. The intersection-counting approach proved significantly more robust than simple line counting, as it effectively distinguished the characteristic networked crack patterns of crizzling from linear features caused by dirt, bubbles, or glass deformations. This high reliability enabled the automated generation of training masks for the U-Net model, substantially reducing the manual annotation burden.

### 4.2 U-Net Segmentation Performance

Two iterations of the U-Net model were developed and evaluated. The initial model (U-Net Crizzling 1.0) was trained on 1,223 images and demonstrated strong performance on crack patterns similar to those in the training set. However, it exhibited limitations in detecting large cracks, as the training data primarily contained medium-to-small crack patterns (Figure 8).

![Figure 8. U-Net Crizzling 1.0 heatmap results. Top: original glass image. Middle: detected crack probability map. Bottom: overlay of detection on original image.](figures/fig6_unet_v1_heatmap.png)

*Figure 8. U-Net Crizzling 1.0 heatmap results on an independent test image. Top: original microscopic image. Middle: detected crack probability map. Bottom: overlay visualisation. The model successfully detects fine cracks but shows reduced sensitivity to larger crack structures.*

The expanded model (U-Net Crizzling 2.0), trained on 1,551 images including additional manually refined masks, showed measurable improvements (Figure 9):

- **Improved generalisation:** The discrepancy between training and validation loss was reduced from 34% to 28%, indicating better performance on unseen data.
- **Faster convergence:** Early stopping was triggered at epoch 50 (vs. 60), suggesting that the expanded dataset provided more informative training examples.
- **Enhanced crack detection:** The addition of diverse crack morphologies in the training set improved the model's ability to detect a wider range of crack patterns.

![Figure 9. U-Net Crizzling 2.0 heatmap results. Top: original glass image. Middle: detected crack probability map showing improved sensitivity. Bottom: overlay of detection on original image.](figures/fig7_unet_v2_heatmap.png)

*Figure 9. U-Net Crizzling 2.0 heatmap results on the same test image as Figure 8. Top: original microscopic image. Middle: detected crack probability map. Bottom: overlay visualisation. The updated model shows improved generalisation and broader crack detection capability.*

### 4.3 Crizzling Quantification Over Time

The quantification software was applied to monitor a glass sample over a two-month period, demonstrating the system's capacity for longitudinal deterioration tracking (Table 3).

**Table 3.** Crizzling quantification over time.

| Timepoint | Average Crizzling Percentage |
|-----------|:-:|
| Month 1 | 4.21% |
| Month 2 | 4.56% |

The measured increase from 4.21% to 4.56% (+0.35 percentage points) represents a quantifiable progression in surface deterioration (Figures 10-11). While the absolute values are influenced by the specific areas selected for analysis, the consistent upward trend confirms that the system is capable of detecting progressive crizzling under real-world monitoring conditions.

![Figure 10. Crizzling quantification at Month 1 showing selected analysis areas with individual percentages and a cumulative average of 4.21%.](figures/fig8_crizzling_quantification_month1.png)

*Figure 10. Crizzling quantification at Month 1. Left: microscopic image with heatmap overlay and selected analysis areas (red rectangles) showing individual crizzling percentages. Right: detail of the most recently analysed area with detected cracks highlighted in red. Cumulative average: 4.21%.*

![Figure 11. Crizzling quantification at Month 2 showing increased deterioration with a cumulative average of 4.56%.](figures/fig9_crizzling_quantification_month2.png)

*Figure 11. Crizzling quantification at Month 2. The same analytical approach applied to the same glass sample shows a measurable increase in crack density. Cumulative average: 4.56%, representing a +0.35 percentage point increase over one month.*

### 4.4 Artificial Aging Observations

The artificial aging experiments on potash-lime glass replicas yielded several key observations:

1. **Dry-humid cycle effects:** Crizzling was more pronounced after dry cycles, with water during humid phases appearing to temporarily mask cracks. This observation is consistent with the hypothesis that moisture fills crack interstices, reducing their optical visibility under the microscope.

2. **Crack morphology:** The formation of microscale cracks during extended dry phases closely resembled patterns observed in real-world crizzling-affected historical glass, validating the aging protocol.

3. **Secondary deterioration markers:** Additional phenomena were documented, including the deposition of white and reddish salts on the glass surface, providing supplementary indicators for glass deterioration assessment.

![Figure 12. Microscopic image of an artificially aged glass replica showing the characteristic crizzling crack network.](figures/fig12_aged_glass_sample.png)

*Figure 12. Microscopic image of an artificially aged potash-lime glass replica showing the development of crizzling patterns under controlled environmental cycling.*

### 4.5 U-Net Application to Artificially Aged Samples

An attempt was made to apply the U-Net model to the detection of artificially created micro-cracks in the aged glass replicas (Figure 13). After incorporating images and masks of fine cracks into the training set (U-Net model 2.2), the model's performance on the original crack types decreased, highlighting several challenges:

![Figure 13. U-Net predicted mask on an artificially aged glass sample. Top: original microscopic image. Middle: predicted crack mask. Bottom: overlay.](figures/fig13_unet_predicted_mask.png)

*Figure 13. Application of the U-Net model to an artificially aged glass replica. Top: original microscopic image showing fine crizzling patterns. Middle: model-predicted segmentation mask. Bottom: overlay of prediction on original image.*

- **Scale mismatch:** The artificially induced cracks were significantly finer than the cracks in the original training dataset, potentially falling below the effective resolution of the model's input images.
- **Feature interference:** The model, originally trained on medium-to-large cracks, appeared to treat small crack features as noise, suppressing their detection.
- **Dataset imbalance:** The introduction of fine-crack images created an imbalance that biased the model toward small patterns at the expense of previously learned larger structures.

These findings point to several avenues for improvement, including: increasing the resolution of training images; employing fine-tuning with reduced learning rates to integrate new features without catastrophic forgetting; maintaining balanced representation of all crack scales in the training set; and exploring alternative loss functions (e.g., Dice loss, focal loss) better suited to segmenting fine structures.

## 5. Conclusions

This study presents the first automated AI-based system for the detection and quantification of crizzling in glass artefacts. The integrated approach -- combining precision positioning, synthetic data generation, line detection algorithms, and U-Net deep learning -- demonstrated the feasibility of quantitative, reproducible crack monitoring for preventive conservation applications.

The key achievements of this work include:

- A precision positioning system enabling sub-millimetre reproducible imaging for longitudinal monitoring.
- A synthetic dataset generation pipeline that addressed the scarcity of annotated training data through DALL-E inpainting and data augmentation.
- A line detection algorithm achieving 99.6% reliability in crizzling identification.
- A U-Net segmentation model with improved generalisation (28% train/validation loss discrepancy) capable of generating crack probability heatmaps.
- Quantitative demonstration of progressive crizzling detection (4.21% to 4.56% over two months).

This work supports preventive conservation in several important ways:

1. **Energy-efficient environmental management:** Preservation of crizzling-vulnerable glass currently requires stringent and energy-intensive control of environmental parameters. This tool can assist museums implementing the BIZOT and IIC-ICOM-CC environmental recommendations by serving as an early warning system during climate relaxation transitions, potentially reducing energy consumption while maintaining collection safety.

2. **Risk-group identification:** Managing collections requires identifying the most vulnerable objects that need specific environmental conditions. This tool can evolve into an effective system for selecting objects at higher risk, as changes in crack density represent a measurable indicator of deterioration -- provided sequential measurements are performed.

3. **Advancing scientific understanding:** As the first tool of its kind globally, this system will deliver new insights into the glass cracking process, which remains incompletely understood, with potential impact on environmental standards and conservation recommendations.

Future work will focus on expanding the training dataset with higher-resolution images, improving the model's ability to detect fine cracks through architectural modifications and specialised loss functions, and conducting extended validation studies with historical glass samples from museum collections.

## Acknowledgements

This research was conducted within the GoGreen project (GREEN STRATEGIES TO CONSERVE THE PAST AND PRESERVE THE FUTURE OF CULTURAL HERITAGE), funded by the European Union under Grant Agreement No. 101060768. The authors thank the Stazione Sperimentale del Vetro (SSV) in Murano for the preparation of glass replicas, and Giulia Franceschin (IIT) for her contribution to the research.

## References

Koob, S. P. (2006). *Conservation and Care of Glass Objects*. Archetype Publications.

Kunicki-Goldfinger, J. J., Kierzek, J., Kasprzak, A., & Ma&lstrok;ozi&eogon;cka, B. (2009). Unstable historic glass: Deterioration and conservation. *Studies in Conservation*, 54(sup1), 41-50.

Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation. In *Medical Image Computing and Computer-Assisted Intervention -- MICCAI 2015* (pp. 234-241). Springer.

---

## List of Figures

- **Figure 1.** Precision positioning system. (a) Mounted on optical microscope. (b) Dual-calliper detail.
- **Figure 2.** Synthetic image generation using DALL-E inpainting. (a) Crizzled glass. (b) Non-crizzled glass.
- **Figure 3.** Line intersection detection results.
- **Figure 4.** Automatic mask creation interface.
- **Figure 5.** Touchscreen interface for manual mask refinement.
- **Figure 6.** Positioning tool for temporal image comparison.
- **Figure 7.** Temporal Visualisation Tool in Sequence Display mode.
- **Figure 8.** U-Net Crizzling 1.0 heatmap results.
- **Figure 9.** U-Net Crizzling 2.0 heatmap results.
- **Figure 10.** Crizzling quantification at Month 1 (average: 4.21%).
- **Figure 11.** Crizzling quantification at Month 2 (average: 4.56%).
- **Figure 12.** Artificially aged glass replica microscopic image.
- **Figure 13.** U-Net application to artificially aged glass.

## List of Tables

- **Table 1.** Comparison of U-Net model versions.
- **Table 2.** Glass replica composition.
- **Table 3.** Crizzling quantification over time.
