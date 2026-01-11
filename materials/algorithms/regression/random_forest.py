
import cv2
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error
import matplotlib.pyplot as plt
import json

# Funzione per estrarre caratteristiche avanzate
def extract_advanced_features(image_path):
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    edges = cv2.Canny(image, 100, 200)
    
    # Caratteristiche sulle crepe
    crack_pixels = np.sum(edges > 0)
    total_pixels = edges.size
    crack_density = crack_pixels / total_pixels
    
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour_lengths = [cv2.arcLength(contour, True) for contour in contours]
    average_contour_length = np.mean(contour_lengths) if contour_lengths else 0
    
    # Caratteristiche aggiuntive
    mean_intensity = np.mean(image)
    std_intensity = np.std(image)
    skewness_intensity = np.mean((image - mean_intensity)**3) / (std_intensity**3) if std_intensity != 0 else 0
    kurtosis_intensity = np.mean((image - mean_intensity)**4) / (std_intensity**4) if std_intensity != 0 else 0
    
    return crack_density, average_contour_length, mean_intensity, std_intensity, skewness_intensity, kurtosis_intensity

# Carica le immagini e i target dal file JSON
with open("intersections.json", 'r') as file:
    image_data = json.load(file)

base_path = '../data/real/data/'

# Estrazione delle caratteristiche
features = []
targets = []
for file, target in image_data.items():
    features.append(extract_advanced_features(base_path + file))
    targets.append(target)

# Creazione del DataFrame delle caratteristiche
df_features = pd.DataFrame(features, columns=['Crack_Density', 'Avg_Crack_Length', 'Mean_Intensity', 'Std_Intensity', 'Skewness_Intensity', 'Kurtosis_Intensity'])
df_targets = pd.Series(targets, name='Deterioration')

# Normalizzazione delle caratteristiche
df_features = (df_features - df_features.mean()) / df_features.std()

# Costruzione del modello di regressione
X_train, X_test, y_train, y_test = train_test_split(df_features, df_targets, test_size=0.2, random_state=42)
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Valutazione del modello
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)

print(f'Mean Squared Error: {mse}')

# Visualizzazione del DataFrame delle caratteristiche
print(df_features)

# Visualizzazione dei risultati del modello
plt.scatter(y_test, y_pred)
plt.xlabel('Valori Reali')
plt.ylabel('Valori Predetti')
plt.title('Valori Reali vs Valori Predetti')
plt.show()


# Funzione per estrarre caratteristiche relative alle crepe
def extract_crack_features(image_path):
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    # Applicare un filtro di Canny per rilevare i bordi (crepe)
    edges = cv2.Canny(image, 100, 200)
    
    # Calcolare il numero di pixel che rappresentano crepe
    crack_pixels = np.sum(edges > 0)
    total_pixels = edges.size
    crack_density = crack_pixels / total_pixels
    
    # Calcolare la lunghezza media delle crepe
    # Trova i contorni delle crepe
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour_lengths = [cv2.arcLength(contour, True) for contour in contours]
    if contour_lengths:
        average_contour_length = np.mean(contour_lengths)
    else:
        average_contour_length = 0
    
    return crack_density, average_contour_length



# Estrazione delle caratteristiche
features = []
targets = []
for file, target in image_data.items():
    features.append(extract_crack_features(base_path + file))
    targets.append(target)

# Creazione del DataFrame delle caratteristiche
df_features = pd.DataFrame(features, columns=['Crack_Density', 'Avg_Crack_Length'])
df_targets = pd.Series(targets, name='Deterioration')

# Costruzione del modello di regressione
X_train, X_test, y_train, y_test = train_test_split(df_features, df_targets, test_size=0.2, random_state=42)
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Valutazione del modello
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)

print(f'Mean Squared Error: {mse}')

# Visualizzazione del DataFrame delle caratteristiche
print(df_features)

# Visualizzazione dei risultati del modello
plt.scatter(y_test, y_pred)
plt.xlabel('Valori Reali')
plt.ylabel('Valori Predetti')
plt.title('Valori Reali vs Valori Predetti')
plt.show()
