"""
Machine Learning model for repository quality prediction.
Uses Random Forest classifier trained on analyzed repositories.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

# Feature names for the model
FEATURE_NAMES = [
    'stars',
    'forks',
    'watchers',
    'open_issues',
    'size_kb',
    'has_readme',
    'readme_length',
    'has_docs',
    'has_wiki',
    'has_tests',
    'has_ci',
    'has_license',
    'num_languages',
    'days_since_push',
    'days_since_created',
]


def extract_features(repo) -> List[float]:
    """
    Extract ML features from a repository.
    
    Args:
        repo: Repository model instance
        
    Returns:
        List of 15 feature values
    """
    from django.utils import timezone
    
    now = timezone.now()
    
    days_since_push = 0
    if repo.pushed_at:
        days_since_push = (now - repo.pushed_at).days
    
    days_since_created = (now - repo.created_at).days
    
    features = [
        float(repo.stars),
        float(repo.forks),
        float(repo.watchers),
        float(repo.open_issues),
        float(repo.size_kb),
        float(repo.has_readme),
        float(repo.readme_length),
        float(repo.has_docs),
        float(repo.has_wiki),
        float(repo.has_tests),
        float(repo.has_ci),
        float(repo.has_license),
        float(len(repo.languages) if repo.languages else 0),
        float(days_since_push),
        float(days_since_created),
    ]
    
    return features


def load_model():
    """
    Load the trained model from disk.
    
    Returns:
        Trained model or None if not found
    """
    try:
        import joblib
        model_path = Path(settings.BASE_DIR) / 'ml_models' / 'quality_model.joblib'
        
        if model_path.exists():
            return joblib.load(model_path)
        return None
    except Exception as e:
        logger.error(f"Error loading ML model: {e}")
        return None


def save_model(model, metrics: Dict):
    """
    Save trained model to disk.
    """
    try:
        import joblib
        model_dir = Path(settings.BASE_DIR) / 'ml_models'
        model_dir.mkdir(exist_ok=True)
        
        model_path = model_dir / 'quality_model.joblib'
        joblib.dump(model, model_path)
        
        # Save metadata
        metadata = {
            'trained_at': datetime.now().isoformat(),
            'metrics': metrics,
            'features': FEATURE_NAMES,
        }
        
        import json
        metadata_path = model_dir / 'model_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Model saved to {model_path}")
        
    except Exception as e:
        logger.error(f"Error saving ML model: {e}")


def train_quality_model() -> Dict:
    """
    Train the quality prediction model.
    
    Returns:
        Dict with training metrics
    """
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_absolute_error, r2_score
    
    from apps.repositories.models import Repository
    
    logger.info("Training quality prediction model")
    
    # Get analyzed repositories
    repos = Repository.objects.filter(
        analyzed_at__isnull=False,
        quality_score__gt=0
    )
    
    if repos.count() < 50:
        logger.warning(f"Not enough data to train model ({repos.count()} repos)")
        return {'error': 'Not enough training data', 'count': repos.count()}
    
    # Extract features and labels
    X = []
    y = []
    
    for repo in repos:
        try:
            features = extract_features(repo)
            X.append(features)
            y.append(repo.quality_score)
        except Exception as e:
            logger.warning(f"Error extracting features for repo {repo.id}: {e}")
    
    X = np.array(X)
    y = np.array(y)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    # Train model
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    
    metrics = {
        'mae': float(mean_absolute_error(y_test, y_pred)),
        'r2': float(r2_score(y_test, y_pred)),
        'samples_train': len(X_train),
        'samples_test': len(X_test),
        'feature_importance': dict(zip(FEATURE_NAMES, model.feature_importances_.tolist())),
    }
    
    # Save model
    save_model(model, metrics)
    
    logger.info(f"Model trained: MAE={metrics['mae']:.2f}, R2={metrics['r2']:.3f}")
    
    return metrics


def predict_quality(repo) -> Optional[int]:
    """
    Predict quality score for a repository.
    
    Args:
        repo: Repository model instance
        
    Returns:
        Predicted score (0-100) or None if model not available
    """
    model = load_model()
    if model is None:
        return None
    
    try:
        features = extract_features(repo)
        prediction = model.predict([features])[0]
        return int(max(0, min(100, prediction)))
    except Exception as e:
        logger.error(f"Error predicting quality for repo {repo.id}: {e}")
        return None
