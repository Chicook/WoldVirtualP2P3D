"""
RF_SL1_6.py - Naive Bayes Avanzado
Optimizado con clases inline y estructura eficiente.
"""

import numpy as np
import logging
import time
import pickle
from typing import Dict, Any, List, Optional, Tuple


class NeuronaMemoriaBase:
    def __init__(self, input_size: int, output_size: int, nombre: str = "Neurona"):
        self.input_size = int(input_size)
        self.output_size = int(output_size)
        self.nombre = str(nombre)
        self.pesos = None
        self.sesgo = None
        self.historial_activaciones: List[np.ndarray] = []
        self.historial_gradientes: List[Dict[str, np.ndarray]] = []
        self.pasos = 0

    def inicializar_pesos(self) -> None:
        raise NotImplementedError

    def forward(self, e: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def obtener_estadisticas(self) -> Dict[str, Any]:
        stats = {
            'nombre': self.nombre, 'input_size': self.input_size,
            'output_size': self.output_size, 'pasos': self.pasos,
            'historial_activaciones_len': len(self.historial_activaciones),
            'historial_gradientes_len': len(self.historial_gradientes),
        }
        if self.pesos is not None:
            stats['pesos_shape'] = self.pesos.shape
            stats['pesos_size'] = self.pesos.size
        if self.sesgo is not None:
            stats['sesgo_shape'] = self.sesgo.shape
        return stats

    def resetear_historial(self) -> None:
        self.historial_activaciones.clear()
        self.historial_gradientes.clear()

    def info(self) -> str:
        return f"{self.nombre}(in={self.input_size},out={self.output_size},pasos={self.pasos})"

    def params_count(self) -> int:
        total = 0
        if self.pesos is not None: total += self.pesos.size
        if self.sesgo is not None: total += self.sesgo.size
        return total

logger = logging.getLogger(__name__)


class NaiveBayesOptimizer(NeuronaMemoriaBase):
    def __init__(self, input_size: int = 4, output_size: int = 8, nombre: str = "NaiveBayesOptimizer"):
        super().__init__(input_size, output_size, nombre)
        self.inicializar_pesos()
        self._var_smoothing: float = 1e-9
        self._distribution: str = "gaussian"
        self._classes: Optional[np.ndarray] = None
        self._class_priors: Optional[np.ndarray] = None
        self._feature_mean: Optional[Dict[int, np.ndarray]] = None
        self._feature_var: Optional[Dict[int, np.ndarray]] = None
        self._is_fitted: bool = False
        self._n_samples: int = 0
        self._convergence_history: List[float] = []
        self._training_time: float = 0.0
        self._accuracy: float = 0.0

    def inicializar_pesos(self) -> None:
        std = 0.1
        self.pesos = np.random.randn(self.input_size, self.output_size).astype(np.float32) * std
        self.sesgo = np.zeros((1, self.output_size), dtype=np.float32)

    def forward(self, entrada: np.ndarray) -> np.ndarray:
        if self.pesos is None: self.inicializar_pesos()
        salida = np.dot(entrada, self.pesos) + self.sesgo
        self.historial_activaciones.append(salida.copy())
        self.pasos += 1
        return salida

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if not self._is_fitted: raise RuntimeError("Modelo no entrenado")
        n = len(X)
        n_classes = len(self._classes)
        log_probs = np.zeros((n, n_classes))
        for c in range(n_classes):
            prior = float(self._class_priors[c])
            log_prior = np.log(max(1e-8, prior))
            class_probs = np.zeros(n)
            for feat in range(self.input_size):
                mean = self._feature_mean[feat][c]
                var = self._feature_var[feat][c]
                diff = X[:, feat] - mean
                log_lik = -0.5 * np.log(2 * np.pi * var + self._var_smoothing)
                log_lik += -(diff ** 2) / (2 * var + self._var_smoothing)
                class_probs += log_lik
            log_probs[:, c] = log_prior + class_probs
        return self._softmax(log_probs)

    def predict(self, X: np.ndarray) -> np.ndarray:
        probs = self.predict_proba(X)
        return self._classes[np.argmax(probs, axis=1)]

    def _softmax(self, x: np.ndarray) -> np.ndarray:
        e = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return e / np.sum(e, axis=-1, keepdims=True)

    def compute_loss(self, prediccion: np.ndarray, objetivo: np.ndarray) -> float:
        if prediccion.ndim > 1 and prediccion.shape[1] > 1:
            ce = -np.log(np.clip(prediccion[np.arange(len(prediccion)), objetivo.astype(int)], 1e-8, 1))
            return float(np.mean(ce))
        diff = prediccion - objetivo
        return float(np.mean(diff ** 2))

    def compute_accuracy(self, X: np.ndarray, y: np.ndarray) -> float:
        pred = self.predict(X)
        return float(np.mean(pred == y.flatten()))

    def backward(self, gradiente_salida: np.ndarray, entrada: np.ndarray):
        grad_pesos = np.dot(entrada.T, gradiente_salida)
        grad_sesgo = np.sum(gradiente_salida, axis=0, keepdims=True)
        self.historial_gradientes.append({'pesos': grad_pesos.copy(), 'norma': float(np.linalg.norm(grad_pesos))})
        return grad_pesos, grad_sesgo

    def fit(self, X: np.ndarray, y: np.ndarray, epochs: int = 1, verbose: bool = False) -> List[float]:
        t0 = time.perf_counter()
        y_int = y.astype(int) if y.dtype != int else y
        self._classes = np.unique(y_int)
        self._n_samples = len(X)
        n_classes = len(self._classes)
        self._class_priors = np.zeros(n_classes)
        self._feature_mean = {}
        self._feature_var = {}
        for c in range(n_classes):
            mask = y_int == c
            self._class_priors[c] = max(1e-8, len(X[mask]) / len(X))
            for feat in range(self.input_size):
                feat_vals = X[mask][:, feat]
                if self._distribution == "gaussian":
                    self._feature_mean.setdefault(feat, np.zeros(n_classes))
                    self._feature_var.setdefault(feat, np.ones(n_classes))
                    self._feature_mean[feat][c] = float(np.mean(feat_vals))
                    self._feature_var[feat][c] = max(1e-8, float(np.var(feat_vals)))
                else:
                    self._feature_mean.setdefault(feat, np.zeros(n_classes))
                    self._feature_var.setdefault(feat, np.ones(n_classes))
                    self._feature_mean[feat][c] = float(np.mean(feat_vals))
                    self._feature_var[feat][c] = max(1e-8, float(np.var(feat_vals)) + self._var_smoothing)
        self._is_fitted = True
        self._accuracy = self.compute_accuracy(X, y_int)
        losses = []
        for epoch in range(max(1, epochs)):
            pred = self.predict_proba(X)
            pred_classes = self._classes[np.argmax(pred, axis=1)]
            loss = self.compute_loss(pred.astype(float), y_int.astype(float))
            losses.append(loss)
            self._convergence_history.append(loss)
            if verbose and (epoch + 1) % 5 == 0:
                logger.info(f"NB Epoch {epoch+1}, loss={loss:.6f}")
        self._training_time = time.perf_counter() - t0
        return losses

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        acc = self.compute_accuracy(X, y)
        pred = self.predict(X)
        mse = self.compute_loss(pred.astype(float), y.flatten().astype(float))
        return {'accuracy': acc, 'mse': mse, 'n_samples': len(X)}

    def obtener_estadisticas(self) -> Dict[str, Any]:
        stats = super().obtener_estadisticas()
        stats['distribution'] = self._distribution
        stats['var_smoothing'] = self._var_smoothing
        stats['is_fitted'] = self._is_fitted
        stats['n_classes'] = len(self._classes) if self._classes is not None else 0
        stats['accuracy'] = self._accuracy
        stats['training_time'] = self._training_time
        if self._convergence_history:
            stats['final_loss'] = float(self._convergence_history[-1])
        return stats

    def verificar_estabilidad(self) -> Dict[str, bool]:
        ok = {'pesos_inicializados': self.pesos is not None}
        if self.pesos is not None:
            ok['pesos_no_explosivos'] = float(np.max(np.abs(self.pesos))) < 10.0
            ok['pesos_no_nan'] = not bool(np.any(np.isnan(self.pesos)))
            ok['estado_entrenado'] = self._is_fitted
            ok['priores_inicializados'] = self._class_priors is not None
        return ok

    def save(self, filepath: str) -> None:
        state = {
            'pesos': self.pesos, 'sesgo': self.sesgo, 'nombre': self.nombre,
            'input_size': self.input_size, 'output_size': self.output_size,
            'var_smoothing': self._var_smoothing, 'distribution': self._distribution,
            'is_fitted': self._is_fitted, 'pasos': self.pasos,
            'class_priors': self._class_priors, 'feature_mean': self._feature_mean,
            'feature_var': self._feature_var, 'accuracy': self._accuracy,
            'convergence_history': self._convergence_history,
        }
        with open(filepath, 'wb') as f: pickle.dump(state, f)

    def load(self, filepath: str) -> None:
        with open(filepath, 'rb') as f: state = pickle.load(f)
        self.__dict__.update({k: v for k, v in state.items() if k != 'convergence_history'})
        self._convergence_history = state.get('convergence_history', [])

    def get_config(self) -> Dict[str, Any]:
        return {
            'nombre': self.nombre, 'input_size': self.input_size, 'output_size': self.output_size,
            'distribution': self._distribution, 'var_smoothing': self._var_smoothing,
        }

    def summary(self) -> str:
        cfg = self.get_config()
        stats = self.obtener_estadisticas()
        return "\n".join([
            f"=== {cfg['nombre']} ===",
            f"Dist: {cfg['distribution']}, Smoothing: {cfg['var_smoothing']}",
            f"Input: {cfg['input_size']}, Output: {cfg['output_size']}",
            f"Fitted: {stats.get('is_fitted', False)}, Acc: {stats.get('accuracy', 0):.4f}",
            f"Classes: {stats.get('n_classes', 0)}, Params: {self.params_count()}",
        ])

    def __str__(self) -> str:
        return f"{self.nombre}(ent={self.input_size},sal={self.output_size})"


class GaussianDistribution:
    @staticmethod
    def pdf(x: np.ndarray, mean: float, var: float) -> np.ndarray:
        return np.exp(-0.5 * ((x - mean) ** 2) / (var + 1e-8)) / np.sqrt(2 * np.pi * (var + 1e-8))

    @staticmethod
    def log_pdf(x: np.ndarray, mean: float, var: float) -> np.ndarray:
        return -0.5 * np.log(2 * np.pi * (var + 1e-8)) - ((x - mean) ** 2) / (2 * (var + 1e-8))

    @staticmethod
    def fit(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        return np.mean(X, axis=0), np.var(X, axis=0) + 1e-8


class LaplaceSmoother:
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha

    def smooth(self, counts: np.ndarray, n_classes: int) -> np.ndarray:
        return (counts + self.alpha) / (counts.sum() + self.alpha * n_classes)

    def get_smoothed_prob(self, count: float, total: float, n_classes: int) -> float:
        return (count + self.alpha) / (total + self.alpha * n_classes)


class FeatureLikelihood:
    def __init__(self, n_features: int, n_classes: int, distribution: str = "gaussian"):
        self.n_features = n_features
        self.n_classes = n_classes
        self.distribution = distribution
        self._means = np.zeros((n_features, n_classes))
        self._vars = np.ones((n_features, n_classes))

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        for c in range(self.n_classes):
            mask = y == c
            for f in range(self.n_features):
                self._means[f][c] = float(np.mean(X[mask][:, f])) if mask.sum() > 0 else 0.0
                self._vars[f][c] = max(1e-8, float(np.var(X[mask][:, f]))) if mask.sum() > 0 else 1.0

    def get_means(self) -> np.ndarray: return self._means.copy()

    def get_vars(self) -> np.ndarray: return self._vars.copy()


class PriorEstimator:
    def __init__(self, smoothing: float = 1e-8):
        self.smoothing = smoothing

    def estimate(self, y: np.ndarray, n_classes: int) -> np.ndarray:
        counts = np.bincount(y.astype(int), minlength=n_classes)
        return (counts + self.smoothing) / (counts.sum() + self.smoothing * n_classes)

    def log_prior(self, y: np.ndarray, n_classes: int) -> np.ndarray:
        priors = self.estimate(y, n_classes)
        return np.log(np.maximum(1e-8, priors))


class BayesianClassifier:
    def __init__(self, distribution: str = "gaussian", var_smoothing: float = 1e-9):
        self.distribution = distribution
        self.var_smoothing = var_smoothing
        self.prior = PriorEstimator()
        self.likelihood = None
        self._is_fitted = False

