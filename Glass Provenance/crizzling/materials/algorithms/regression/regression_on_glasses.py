import os
import cv2
import numpy as np
import math
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split

# Define the neural network architecture for regression
class RegressionModel(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super(RegressionModel, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(hidden_size, output_size)
        
    def forward(self, x):
        out = self.fc1(x)
        out = self.relu(out)
        out = self.fc2(out)
        return out

# Define a custom dataset class to load and preprocess the data
class LineIntersectionsDataset(Dataset):
    def __init__(self, data, transform=None):
        self.data = data
        self.transform = transform
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        image_path, intersection_count = self.data[idx]
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        # Perform any necessary preprocessing here
        if self.transform:
            image = self.transform(image)
        return image.flatten(), intersection_count

# Function to extract features from the images
def extract_features(image):
    # You can define your feature extraction logic here
    # For simplicity, we're just flattening the image
    return image.flatten()

# Function to train the regression model
def train_regression_model(dataset, input_size, hidden_size, output_size, num_epochs, batch_size):
    # Split dataset into training and validation sets
    train_set, val_set = train_test_split(dataset, test_size=0.2, random_state=42)
    
    train_loader = DataLoader(train_set, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=batch_size)
    
    model = RegressionModel(input_size, hidden_size, output_size)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    
    for epoch in range(num_epochs):
        model.train()
        train_loss = 0.0
        for inputs, targets in train_loader:
            optimizer.zero_grad()
            outputs = model(inputs.float())
            loss = criterion(outputs, targets.float().unsqueeze(1))
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * inputs.size(0)
        
        train_loss /= len(train_loader.dataset)
        
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for inputs, targets in val_loader:
                outputs = model(inputs.float())
                loss = criterion(outputs, targets.float().unsqueeze(1))
                val_loss += loss.item() * inputs.size(0)
        
        val_loss /= len(val_loader.dataset)
        
        print(f'Epoch {epoch+1}/{num_epochs}, Train Loss: {train_loss}, Val Loss: {val_loss}')
    
    return model

# Function to predict the number of intersections using the trained model
def predict_intersections(model, image_path):
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    features = extract_features(image)
    features_tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    with torch.no_grad():
        intersections = model(features_tensor).item()
    return intersections

# Main function
def main():
    # Set random seed for reproducibility
    torch.manual_seed(42)
    
    # Define parameters
    input_size = 10000  # Update this based on the size of your extracted features
    hidden_size = 100
    output_size = 1
    num_epochs = 10
    batch_size = 32
    
    # Load your dataset (replace this with your dataset loading logic)
    data = [...]  # List of tuples (image_path, intersection_count)
    
    # Create a custom dataset
    dataset = LineIntersectionsDataset(data, transform=None)  # You can add transformations if needed
    
    # Train the regression model
    model = train_regression_model(dataset, input_size, hidden_size, output_size, num_epochs, batch_size)
    
    # Example of predicting intersections for a new image
    image_path = 'new_image.jpg'
    predicted_intersections = predict_intersections(model, image_path)
    print(f'Predicted number of intersections for {image_path}: {predicted_intersections}')

if __name__ == '__main__':
    main()
