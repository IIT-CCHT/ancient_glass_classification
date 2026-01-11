import cv2
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, VotingRegressor
from xgboost import XGBRegressor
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
    
    # Statistiche locali sulle crepe
    num_contours = len(contours)
    max_contour_length = np.max(contour_lengths) if contour_lengths else 0
    min_contour_length = np.min(contour_lengths) if contour_lengths else 0
    
    # Caratteristiche aggiuntive
    mean_intensity = np.mean(image)
    std_intensity = np.std(image)
    skewness_intensity = np.mean((image - mean_intensity)**3) / (std_intensity**3) if std_intensity != 0 else 0
    kurtosis_intensity = np.mean((image - mean_intensity)**4) / (std_intensity**4) if std_intensity != 0 else 0
    
    return crack_density, average_contour_length, mean_intensity, std_intensity, skewness_intensity, kurtosis_intensity, num_contours, max_contour_length, min_contour_length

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
df_features = pd.DataFrame(features, columns=['Crack_Density', 'Avg_Crack_Length', 'Mean_Intensity', 'Std_Intensity', 'Skewness_Intensity', 'Kurtosis_Intensity', 'Num_Contours', 'Max_Contour_Length', 'Min_Contour_Length'])
df_targets = pd.Series(targets, name='Deterioration')

# Utilizzo solo delle caratteristiche più importanti
important_features = df_features[['Avg_Crack_Length', 'Skewness_Intensity', 'Num_Contours', 'Max_Contour_Length', 'Min_Contour_Length']]

# Normalizzazione delle caratteristiche
important_features = (important_features - important_features.mean()) / important_features.std()

# Definire la ricerca degli iperparametri per RandomForest
rf_param_grid = {
    'n_estimators': [100, 200, 300],
    'max_depth': [None, 10, 20, 30],
    'min_samples_split': [2, 5, 10],
    'min_samples_leaf': [1, 2, 4]
}
rf_search = GridSearchCV(RandomForestRegressor(random_state=42), rf_param_grid, cv=5, n_jobs=-1, scoring='neg_mean_squared_error')
rf_search.fit(important_features, df_targets)
rf_best = rf_search.best_estimator_

# Definire la ricerca degli iperparametri per GradientBoosting
gb_param_grid = {
    'n_estimators': [100, 200, 300],
    'learning_rate': [0.01, 0.1, 0.2],
    'max_depth': [3, 4, 5],
    'min_samples_split': [2, 5, 10],
    'min_samples_leaf': [1, 2, 4]
}
gb_search = GridSearchCV(GradientBoostingRegressor(random_state=42), gb_param_grid, cv=5, n_jobs=-1, scoring='neg_mean_squared_error')
gb_search.fit(important_features, df_targets)
gb_best = gb_search.best_estimator_

# Definire la ricerca degli iperparametri per XGBoost
xgb_param_grid = {
    'n_estimators': [100, 200, 300],
    'learning_rate': [0.01, 0.1, 0.2],
    'max_depth': [3, 4, 5],
    'min_child_weight': [1, 3, 5]
}
xgb_search = GridSearchCV(XGBRegressor(random_state=42), xgb_param_grid, cv=5, n_jobs=-1, scoring='neg_mean_squared_error')
xgb_search.fit(important_features, df_targets)
xgb_best = xgb_search.best_estimator_

# Costruzione del modello di regressione combinato con i migliori stimatori
voting_regressor = VotingRegressor(estimators=[('rf', rf_best), ('gb', gb_best), ('xgb', xgb_best)])
voting_regressor.fit(important_features, df_targets)

# Valutazione del modello
X_train, X_test, y_train, y_test = train_test_split(important_features, df_targets, test_size=0.2, random_state=42)
voting_regressor.fit(X_train, y_train)
y_pred = voting_regressor.predict(X_test)
mse = mean_squared_error(y_test, y_pred)

print(f'Mean Squared Error: {mse}')

# Visualizzazione del DataFrame delle caratteristiche
print(important_features)

# Visualizzazione dei risultati del modello
plt.scatter(y_test, y_pred)
plt.xlabel('Valori Reali')
plt.ylabel('Valori Predetti')
plt.title('Valori Reali vs Valori Predetti')
plt.show()
