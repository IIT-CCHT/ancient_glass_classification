(fonte ChatGPT)
Certainly! Below is an example code using TensorFlow in Python to train a simple CNN classifier for classifying images of glass degradation into two main classes: low degradation and high degradation. This code assumes that you have organized your dataset according to the structure described earlier, with images and associated metadata.

```python
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# Define paths to training and testing data
train_data_dir = 'path/to/training/data'
test_data_dir = 'path/to/testing/data'

# Define image dimensions and batch size
img_height, img_width = 224, 224
batch_size = 32

# Create data generators for training and testing
train_datagen = ImageDataGenerator(rescale=1./255)
train_generator = train_datagen.flow_from_directory(
    train_data_dir,
    target_size=(img_height, img_width),
    batch_size=batch_size,
    class_mode='binary')

test_datagen = ImageDataGenerator(rescale=1./255)
test_generator = test_datagen.flow_from_directory(
    test_data_dir,
    target_size=(img_height, img_width),
    batch_size=batch_size,
    class_mode='binary')

# Define the CNN model
model = models.Sequential([
    layers.Conv2D(32, (3, 3), activation='relu', input_shape=(img_height, img_width, 3)),
    layers.MaxPooling2D((2, 2)),
    layers.Conv2D(64, (3, 3), activation='relu'),
    layers.MaxPooling2D((2, 2)),
    layers.Conv2D(128, (3, 3), activation='relu'),
    layers.MaxPooling2D((2, 2)),
    layers.Conv2D(128, (3, 3), activation='relu'),
    layers.MaxPooling2D((2, 2)),
    layers.Flatten(),
    layers.Dense(256, activation='relu'),
    layers.Dropout(0.5),
    layers.Dense(1, activation='sigmoid')
])

# Compile the model
model.compile(optimizer='adam',
              loss='binary_crossentropy',
              metrics=['accuracy'])

# Train the model
model.fit(
    train_generator,
    steps_per_epoch=train_generator.samples // batch_size,
    epochs=10,
    validation_data=test_generator,
    validation_steps=test_generator.samples // batch_size
)

# Save the trained model
model.save('glass_degradation_classifier.h5')
```

This code uses TensorFlow's `ImageDataGenerator` to load images from directories and preprocess them for training. It then defines a simple CNN model using `Sequential` API and trains it using the training data generator. Finally, it evaluates the model on the testing data generator and saves the trained model to a file named 'glass_degradation_classifier.h5'. 

Make sure to replace `'path/to/training/data'` and `'path/to/testing/data'` with the actual paths to your training and testing data directories. Additionally, adjust the model architecture and hyperparameters as needed for your specific task and dataset.