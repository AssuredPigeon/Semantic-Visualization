#dimensionality_reduction.py
"""
Modulo de reduccion de dimensionalidad para GSGP
Implementa PCA, t-SNE y UMAP para proyectar datos de alta dimension a 2D/3D
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from typing import Tuple, Optional, Dict, List
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import pairwise_distances
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

try:
    import umap
    UMAP_AVAILABLE = True
except ImportError:
    UMAP_AVAILABLE = False
    print("Warning: UMAP not available. Install with: pip install umap-learn")


class DimensionalityReduction:
    """Clase para aplicar metodos de reduccion de dimensionalidad"""
    
    def __init__(self):
        self.method = None
        self.model = None
        self.original_data = None
        self.reduced_data = None
        self.metadata = None
        self.n_components = 2
        self.preprocessing_applied = False

    def prepare_data(self, data_matrix: np.ndarray, metadata: pd.DataFrame = None, apply_scaling: bool = True) -> bool:
        """
        Prepara datos con validación y escalado apropiado
        """
        try:
            if data_matrix is None or len(data_matrix) == 0:
                print("❌ Error: data_matrix is empty")
                return False

            if isinstance(data_matrix, pd.DataFrame):
                data_matrix = data_matrix.values

            if len(data_matrix.shape) != 2:
                print(f"❌ Error: Expected 2D array, got shape {data_matrix.shape}")
                return False

            n_samples, n_features = data_matrix.shape

            if n_samples < 10:
                print(f"⚠️ Warning: Only {n_samples} samples. Dimensionality reduction may be unstable.")
                print("   Recommendation: Use at least 100 samples for reliable results.")

            if n_features < 2:
                print(f"❌ Error: Need at least 2 features, got {n_features}")
                return False

            mask_valid = np.isfinite(data_matrix).all(axis=1)
            n_invalid = (~mask_valid).sum()

            if n_invalid > 0:
                print(f"⚠️ Removing {n_invalid} rows with NaN/Inf values")
                data_matrix = data_matrix[mask_valid]
                if metadata is not None:
                    metadata = metadata.iloc[mask_valid].reset_index(drop=True)

                if len(data_matrix) < 10:
                    print(f"❌ Error: Only {len(data_matrix)} valid samples remaining")
                    return False

            # Outlier check
            z_scores = np.abs((data_matrix - data_matrix.mean(axis=0)) / (data_matrix.std(axis=0) + 1e-10))
            n_outliers = (z_scores > 6).any(axis=1).sum()
            if n_outliers > 0:
                print(f"⚠️ {n_outliers} extreme outliers detected (>6 std) — may distort projections.")

            # Scaling
            if apply_scaling:
                scaler = StandardScaler()
                data_matrix_scaled = scaler.fit_transform(data_matrix)
                self.scaler = scaler
                print("✅ Applied StandardScaler.")
                self.original_data = data_matrix_scaled
                self.original_data_unscaled = data_matrix
                self.preprocessing_applied = True
            else:
                self.original_data = data_matrix
                self.scaler = None
                self.preprocessing_applied = False

            self.metadata = metadata
            print(f"✅ Data prepared: {self.original_data.shape[0]} samples, {self.original_data.shape[1]} features")
            return True

        except Exception as e:
            print(f"❌ Error in prepare_data: {e}")
            import traceback; traceback.print_exc()
            return False
        
    def compute_quality_metrics(self) -> Dict:
        """
        Calcula métricas de calidad de la proyección
        """
        if self.original_data is None or self.reduced_data is None:
            return {}
        
        metrics = {}
        
        try:
            # 1. TRUSTWORTHINESS (¿Los vecinos en proyección son vecinos reales?)
            n_neighbors = min(15, len(self.original_data) - 1)
            
            nn_original = NearestNeighbors(n_neighbors=n_neighbors + 1).fit(self.original_data)
            nn_reduced = NearestNeighbors(n_neighbors=n_neighbors + 1).fit(self.reduced_data)
            
            neighbors_original = nn_original.kneighbors(return_distance=False)[:, 1:]
            neighbors_reduced = nn_reduced.kneighbors(return_distance=False)[:, 1:]
            
            # Trustworthiness: promedio de vecinos compartidos
            trustworthiness_scores = []
            for i in range(len(self.original_data)):
                shared = len(set(neighbors_original[i]) & set(neighbors_reduced[i]))
                trustworthiness_scores.append(shared / n_neighbors)
            
            metrics['trustworthiness'] = float(np.mean(trustworthiness_scores))
            
            # 2. CONTINUITY (¿Los vecinos reales son vecinos en proyección?)
            continuity_scores = []
            for i in range(len(self.original_data)):
                shared = len(set(neighbors_reduced[i]) & set(neighbors_original[i]))
                continuity_scores.append(shared / n_neighbors)
            
            metrics['continuity'] = float(np.mean(continuity_scores))
            
            # 3. STRESS (distorsión de distancias)
            dist_original = pairwise_distances(self.original_data[:1000])  # Subsample para eficiencia
            dist_reduced = pairwise_distances(self.reduced_data[:1000])
            
            stress = np.sqrt(np.sum((dist_original - dist_reduced) ** 2) / np.sum(dist_original ** 2))
            metrics['stress'] = float(stress)
            
            # 4. Métricas específicas del método
            if self.method == 'PCA':
                metrics['variance_ratio'] = self.model.explained_variance_ratio_.tolist()
                metrics['cumulative_variance'] = float(np.sum(self.model.explained_variance_ratio_))
            
            elif self.method == 't-SNE':
                metrics['kl_divergence'] = float(self.model.kl_divergence_)
                metrics['n_iter_final'] = int(self.model.n_iter_)
            
            # 5. INTERPRETACIÓN
            interpretation = []
            
            if metrics.get('trustworthiness', 0) > 0.9:
                interpretation.append("✅ Excellent neighborhood preservation")
            elif metrics.get('trustworthiness', 0) > 0.7:
                interpretation.append("⚠️ Moderate neighborhood preservation")
            else:
                interpretation.append("❌ Poor neighborhood preservation - consider adjusting parameters")
            
            if self.method == 'PCA' and metrics.get('cumulative_variance', 0) < 0.7:
                interpretation.append("⚠️ Low variance explained (<70%) - important information may be lost")
            
            if self.method == 't-SNE' and metrics.get('kl_divergence', 10) > 3.0:
                interpretation.append("⚠️ Poor t-SNE convergence - try increasing n_iter or adjusting perplexity")
            
            metrics['interpretation'] = interpretation
            
            return metrics
            
        except Exception as e:
            print(f"Warning: Could not compute quality metrics: {e}")
            return {}
    
    def apply_pca(self, n_components: int = 2, **kwargs) -> Optional[np.ndarray]:
        """
        Aplica PCA con validación completa
        """
        if self.original_data is None:
            print("❌ Error: No data prepared. Call prepare_data() first")
            return None
        
        try:
            self.method = 'PCA'
            self.n_components = n_components
            
            n_samples, n_features = self.original_data.shape
            
            # VALIDACIÓN CRÍTICA
            if n_components > n_features:
                raise ValueError(
                    f"❌ Cannot reduce to {n_components} components: "
                    f"dataset only has {n_features} features.\n"
                    f"   Maximum components: {n_features}\n"
                    f"   Recommendation: Use n_components <= {n_features}"
                )
            
            if n_components > n_samples:
                raise ValueError(
                    f"❌ Cannot compute {n_components} components: "
                    f"only {n_samples} samples available.\n"
                    f"   Maximum components: {n_samples}\n"
                    f"   Recommendation: Use n_components <= {min(n_samples, n_features)}"
                )
            
            # ADVERTENCIA para componentes altos
            if n_components > n_features * 0.8:
                print(f"⚠️ Warning: Requesting {n_components} components from {n_features} features")
                print(f"   This retains {n_components/n_features*100:.0f}% of dimensions")
                print(f"   Recommendation: Use fewer components for meaningful dimensionality reduction")
            
            # APLICAR PCA
            print(f"🔄 Applying PCA with {n_components} components...")
            self.model = PCA(n_components=n_components, random_state=42, **kwargs)
            self.reduced_data = self.model.fit_transform(self.original_data)
            
            # ANÁLISIS DE VARIANZA
            explained_var = self.model.explained_variance_ratio_
            cumulative_var = np.cumsum(explained_var)
            
            print(f"✅ PCA completed successfully")
            print(f"   Explained variance by component:")
            for i, var in enumerate(explained_var):
                print(f"      PC{i+1}: {var:.4f} ({var*100:.2f}%)")
            print(f"   Cumulative variance: {cumulative_var[-1]:.4f} ({cumulative_var[-1]*100:.2f}%)")
            
            # ADVERTENCIAS DE CALIDAD
            if cumulative_var[-1] < 0.7:
                print(f"⚠️ WARNING: Low variance explained ({cumulative_var[-1]*100:.1f}%)")
                print(f"   Recommendation: Consider using more components or checking data quality")
                
                # Sugerir número óptimo de componentes
                optimal_components = np.argmax(cumulative_var >= 0.9) + 1
                if optimal_components <= n_features:
                    print(f"   Suggestion: Use {optimal_components} components to capture 90% variance")
            
            elif cumulative_var[-1] > 0.95:
                print(f"✅ Excellent variance retention ({cumulative_var[-1]*100:.1f}%)")
            
            return self.reduced_data
            
        except Exception as e:
            print(f"❌ Error applying PCA: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def apply_tsne(self, n_components: int = 2, perplexity: float = None, 
                max_iter: int = 1000, learning_rate: float = 200.0, **kwargs) -> Optional[np.ndarray]:
        """
        Aplica t-SNE con validación robusta de parámetros
        """
        if self.original_data is None:
            print("❌ Error: No data prepared. Call prepare_data() first")
            return None
        
        try:
            self.method = 't-SNE'
            self.n_components = n_components
            
            n_samples = self.original_data.shape[0]
            
            # VALIDACIÓN MÍNIMA DE SAMPLES
            if n_samples < 10:
                raise ValueError(
                    f"t-SNE requires at least 10 samples, got {n_samples}. "
                    f"Consider using PCA instead for small datasets."
                )
            
            # CÁLCULO INTELIGENTE DE PERPLEXITY
            if perplexity is None:
                perplexity = np.clip(n_samples / 5, 5, 50)
                print(f"ℹ️ Auto-selected perplexity: {perplexity:.1f}")
            
            # Validar rango
            max_perplexity = (n_samples - 1) / 3
            if perplexity > max_perplexity:
                old_perplexity = perplexity
                perplexity = max(5.0, max_perplexity * 0.9)
                print(f"⚠️ Adjusted perplexity: {old_perplexity:.1f} → {perplexity:.1f}")
                print(f"   (Maximum for {n_samples} samples: {max_perplexity:.1f})")
            
            # VALIDAR MAX_ITER
            if n_samples > 1000 and max_iter < 1000:
                print(f"⚠️ Warning: Large dataset ({n_samples} samples) with low max_iter ({max_iter})")
                print(f"   Recommendation: Use max_iter >= 1000 for better convergence")
            
            # APLICAR t-SNE con parámetros optimizados
            print(f"🔄 Applying t-SNE...")
            print(f"   Parameters: n_components={n_components}, perplexity={perplexity:.1f}")
            print(f"               max_iter={max_iter}, learning_rate={learning_rate}")
            
            self.model = TSNE(
                n_components=n_components,
                perplexity=perplexity,
                max_iter=max_iter,  # ✅ CORREGIDO: max_iter en lugar de n_iter
                learning_rate=learning_rate,
                init='pca',
                random_state=42,
                verbose=1,
                **kwargs
            )
            
            self.reduced_data = self.model.fit_transform(self.original_data)
            
            # VALIDAR CONVERGENCIA
            kl_div = self.model.kl_divergence_
            print(f"✅ t-SNE completed")
            print(f"   Final KL divergence: {kl_div:.4f}")
            
            if kl_div > 3.0:
                print(f"⚠️ WARNING: Poor convergence (KL={kl_div:.2f} > 3.0)")
                print(f"   Recommendations:")
                print(f"   - Increase max_iter (current: {max_iter}, try: {max_iter * 2})")
                print(f"   - Adjust perplexity (current: {perplexity:.1f}, try: {perplexity * 0.7:.1f} or {perplexity * 1.3:.1f})")
                print(f"   - Try different learning_rate (current: {learning_rate}, try: 100 or 500)")
            elif kl_div < 1.0:
                print(f"✅ Excellent convergence")
            else:
                print(f"✅ Good convergence")
            
            return self.reduced_data
            
        except Exception as e:
            print(f"❌ Error applying t-SNE: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def apply_umap(self, n_components: int = 2, n_neighbors: int = None, 
                min_dist: float = 0.1, metric: str = 'euclidean', **kwargs) -> Optional[np.ndarray]:
        """
        Aplica UMAP con parámetros adaptativos
        """
        if not UMAP_AVAILABLE:
            print("❌ Error: UMAP not installed. Install with: pip install umap-learn")
            return None
        
        if self.original_data is None:
            print("❌ Error: No data prepared. Call prepare_data() first")
            return None
        
        try:
            self.method = 'UMAP'
            self.n_components = n_components
            
            n_samples = self.original_data.shape[0]
            
            # VALIDACIÓN MÍNIMA
            if n_samples < 10:
                raise ValueError(
                    f"UMAP requires at least 10 samples, got {n_samples}. "
                    f"Consider using PCA for small datasets."
                )
            
            # CÁLCULO INTELIGENTE DE n_neighbors
            if n_neighbors is None:
                # Regla empírica: sqrt(n_samples), entre 5 y 50
                n_neighbors = int(np.clip(np.sqrt(n_samples), 5, 50))
                print(f"ℹ️ Auto-selected n_neighbors: {n_neighbors}")
            
            # Validar rango
            if n_neighbors >= n_samples:
                old_neighbors = n_neighbors
                n_neighbors = max(5, n_samples - 2)
                print(f"⚠️ Adjusted n_neighbors: {old_neighbors} → {n_neighbors}")
                print(f"   (Maximum for {n_samples} samples: {n_samples - 1})")
            
            if n_neighbors < 5:
                print(f"⚠️ WARNING: Very low n_neighbors ({n_neighbors})")
                print(f"   UMAP may produce unstable results with n_neighbors < 5")
                print(f"   Recommendation: Use at least 10 neighbors")
            
            # VALIDAR min_dist
            if min_dist < 0.0 or min_dist > 0.99:
                raise ValueError(f"min_dist must be in [0.0, 0.99], got {min_dist}")
            
            # APLICAR UMAP
            print(f"🔄 Applying UMAP...")
            print(f"   Parameters: n_components={n_components}, n_neighbors={n_neighbors}")
            print(f"               min_dist={min_dist}, metric={metric}")
            
            self.model = umap.UMAP(
                n_components=n_components,
                n_neighbors=n_neighbors,
                min_dist=min_dist,
                metric=metric,
                random_state=42,
                verbose=True,
                low_memory=False, # para usar mas RAM
                n_jobs=1, # Single-threaded para evitar conflictos con flask
                **kwargs
            )
            
            self.reduced_data = self.model.fit_transform(self.original_data)
            
            print(f"✅ UMAP completed successfully")
            
            return self.reduced_data
            
        except Exception as e:
            print(f"❌ Error applying UMAP: {e}")
            import traceback
            traceback.print_exc()
            return None
     
    def apply_kernelpca(self, n_components: int = 2, kernel: str = 'rbf', 
                            gamma: float = None, **kwargs):
        """
        Fixed KernelPCA with better error handling
        """
        if self.original_data is None:
            return {'success': False, 'error': 'No data prepared. Call prepare_data() first'}
        
        try:
            from sklearn.decomposition import KernelPCA
            
            n_samples, n_features = self.original_data.shape
            
            # Validate
            if n_components > min(n_samples, n_features):
                return {
                    'success': False,
                    'error': f'Cannot compute {n_components} components from {n_samples} samples and {n_features} features'
                }
            
            # Auto-calculate gamma
            if gamma is None and kernel in ['rbf', 'poly', 'sigmoid']:
                variance = np.var(self.original_data)
                gamma = 1.0 / (n_features * variance) if variance > 0 else 1.0 / n_features
            
            # Build params
            model_params = {
                'n_components': n_components,
                'kernel': kernel,
                'random_state': 42,
                'n_jobs': 1,  # 🔧 FIX: Use single thread to avoid memory issues
                **kwargs
            }
            
            if kernel in ['rbf', 'poly', 'sigmoid'] and gamma is not None:
                model_params['gamma'] = gamma
            
            print(f"🔄 Applying Kernel PCA (kernel={kernel})...")
            
            self.model = KernelPCA(**model_params)
            self.reduced_data = self.model.fit_transform(self.original_data)
            
            # Check for NaN
            if np.isnan(self.reduced_data).any():
                nan_count = np.isnan(self.reduced_data).sum()
                print(f"⚠️ WARNING: {nan_count} NaN values in result")
                
                # Try to salvage
                nan_mask = np.isnan(self.reduced_data).any(axis=1)
                if nan_mask.sum() < len(self.reduced_data) * 0.1:
                    self.reduced_data = self.reduced_data[~nan_mask]
                else:
                    return {'success': False, 'error': 'Too many NaN values in KernelPCA output'}
            
            print(f"✅ Kernel PCA completed")
            return self.reduced_data
            
        except Exception as e:
            print(f"❌ Error in KernelPCA: {e}")
            import traceback
            traceback.print_exc()
            return None
        
    def _restore_original_visualization(self) -> Dict:
        """
        Restaura la visualización original del CSV (sin reducción)
        """
        try:
            print(f"\n{'='*60}")
            print("🔄 RESTORING ORIGINAL VISUALIZATION")
            print(f"{'='*60}")
            
            if not self.is_loaded:
                return {'success': False, 'error': 'No data loaded'}
            
            # Limpiar método de reducción
            self.reduction_method = None
            self.dim_reducer = None
            
            # Obtener visualización activa
            active_viz = self.viz_auto.get_active_visualization()
            
            if not active_viz:
                return {'success': False, 'error': 'No active visualization'}
            
            # 🔥 RESTAURAR VALORES ORIGINALES DEL CSV
            print("   Restoring original CSV data...")
            
            # Recargar desde df_original
            df = self.df_original
            
            # Detectar columnas de componentes
            comp1_idx = 0  # Component 1
            comp2_idx = 1  # Component 2
            comp3_idx = 2 if self.viz_auto.is_3d() else None  # Component 3 (si es 3D)
            
            # Restaurar valores originales
            active_viz.values = df.iloc[:, comp1_idx].tolist()
            active_viz.values2 = df.iloc[:, comp2_idx].tolist()
            
            if self.viz_auto.is_3d() and comp3_idx is not None and len(df.columns) > comp3_idx:
                active_viz.values3 = df.iloc[:, comp3_idx].tolist()
                print(f"   ✅ Restored 3D data: {len(active_viz.values)} points")
            else:
                print(f"   ✅ Restored 2D data: {len(active_viz.values)} points")
            
            # Regenerar colores con el colormap actual
            active_viz.colors = active_viz.generate_colors(active_viz.generations)
            
            print(f"   ✅ Colors regenerated")
            print(f"{'='*60}\n")
            
            return {
                'success': True,
                'method': 'none',
                'message': 'Original CSV data restored',
                'mode': self.viz_auto.get_mode()
            }
            
        except Exception as e:
            print(f"\n{'='*60}")
            print(f"❌ ERROR in _restore_original_visualization:")
            print(f"{'='*60}")
            import traceback
            traceback.print_exc()
            print(f"{'='*60}\n")
            
            return {
                'success': False,
                'error': f'Error restoring original data: {str(e)}'
            }

    def apply_method(self, method: str, n_components: int = 2, **kwargs) -> Optional[np.ndarray]:
        """
        Aplica el método de reducción especificado
        
        Args:
            method: 'PCA', 't-SNE', 'UMAP' o 'KernelPCA'
            n_components: Número de componentes (2 o 3)
            **kwargs: Parámetros específicos del método
            
        Returns:
            Array con datos reducidos o None si falla
        """
        method = method.upper()
        
        if method == 'PCA':
            return self.apply_pca(n_components, **kwargs)
        elif method == 'T-SNE':
            return self.apply_tsne(n_components, **kwargs)
        elif method == 'UMAP':
            return self.apply_umap(n_components, **kwargs)
        elif method == 'KERNELPCA':
            return self.apply_kernelpca(n_components, **kwargs)
        else:
            print(f"Error: Unknown method '{method}'. Use 'PCA', 't-SNE', 'UMAP' or 'KernelPCA'")
            return None

    def get_reduced_dataframe(self) -> Optional[pd.DataFrame]:
        """
        Retorna DataFrame con datos reducidos y metadata
        
        Returns:
            DataFrame con componentes y metadata
        """
        if self.reduced_data is None:
            print("Error: No reduced data available. Apply a method first")
            return None
        
        try:
            # Crear DataFrame con componentes
            if self.n_components == 2:
                df = pd.DataFrame(
                    self.reduced_data,
                    columns=['Component_1', 'Component_2']
                )
            elif self.n_components == 3:
                df = pd.DataFrame(
                    self.reduced_data,
                    columns=['Component_1', 'Component_2', 'Component_3']
                )
            else:
                df = pd.DataFrame(
                    self.reduced_data,
                    columns=[f'Component_{i+1}' for i in range(self.n_components)]
                )
            
            # Agregar metadata si existe
            if self.metadata is not None:
                # Resetear indices para asegurar alineacion
                df = df.reset_index(drop=True)
                metadata_reset = self.metadata.reset_index(drop=True)
                
                # Concatenar
                df = pd.concat([df, metadata_reset], axis=1)
            
            return df
            
        except Exception as e:
            print(f"Error creating DataFrame: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def create_2d_plot(self, color_by: str = None, title: str = None) -> Optional[go.Figure]:
        """
        Crea grafica 2D de los datos reducidos
        
        Args:
            color_by: Columna para colorear puntos
            title: Titulo de la grafica
            
        Returns:
            Figura de Plotly
        """
        df = self.get_reduced_dataframe()
        if df is None or 'Component_1' not in df.columns:
            return None
        
        try:
            if title is None:
                title = f'{self.method} Projection (2D)'
            
            # Determinar colores
            if color_by and color_by in df.columns:
                colors = df[color_by]
                colorscale = 'Viridis'
                showscale = True
            else:
                colors = '#818cf8'
                colorscale = None
                showscale = False
            
            # Crear figura
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=df['Component_1'],
                y=df['Component_2'],
                mode='markers',
                marker=dict(
                    size=8,
                    color=colors,
                    colorscale=colorscale,
                    showscale=showscale,
                    line=dict(width=0),
                    opacity=0.7
                ),
                text=self._generate_hover_text(df),
                hoverinfo='text',
                showlegend=False
            ))
            
            fig.update_layout(
                title=dict(
                    text=title,
                    font=dict(size=24, color='white')
                ),
                xaxis=dict(
                    title='Component 1',
                    gridcolor='rgba(255,255,255,0.1)',
                    color='white'
                ),
                yaxis=dict(
                    title='Component 2',
                    gridcolor='rgba(255,255,255,0.1)',
                    color='white'
                ),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                hovermode='closest'
            )
            
            return fig
            
        except Exception as e:
            print(f"Error creating 2D plot: {e}")
            return None
    
    def create_3d_plot(self, color_by: str = None, title: str = None) -> Optional[go.Figure]:
        """
        Crea grafica 3D de los datos reducidos
        
        Args:
            color_by: Columna para colorear puntos
            title: Titulo de la grafica
            
        Returns:
            Figura de Plotly
        """
        df = self.get_reduced_dataframe()
        if df is None or 'Component_3' not in df.columns:
            return None
        
        try:
            if title is None:
                title = f'{self.method} Projection (3D)'
            
            # Determinar colores
            if color_by and color_by in df.columns:
                colors = df[color_by]
                colorscale = 'Viridis'
                showscale = True
            else:
                colors = '#818cf8'
                colorscale = None
                showscale = False
            
            # Crear figura
            fig = go.Figure()
            
            fig.add_trace(go.Scatter3d(
                x=df['Component_1'],
                y=df['Component_2'],
                z=df['Component_3'],
                mode='markers',
                marker=dict(
                    size=6,
                    color=colors,
                    colorscale=colorscale,
                    showscale=showscale,
                    line=dict(width=0),
                    opacity=0.7
                ),
                text=self._generate_hover_text(df),
                hoverinfo='text',
                showlegend=False
            ))
            
            fig.update_layout(
                title=dict(
                    text=title,
                    font=dict(size=24, color='white')
                ),
                scene=dict(
                    xaxis=dict(title='Component 1', gridcolor='rgba(255,255,255,0.1)'),
                    yaxis=dict(title='Component 2', gridcolor='rgba(255,255,255,0.1)'),
                    zaxis=dict(title='Component 3', gridcolor='rgba(255,255,255,0.1)'),
                    bgcolor='rgba(0,0,0,0)'
                ),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                hovermode='closest'
            )
            
            return fig
            
        except Exception as e:
            print(f"Error creating 3D plot: {e}")
            return None
    
    def _generate_hover_text(self, df: pd.DataFrame) -> List[str]:
        """Genera texto de hover para cada punto"""
        texts = []
        
        for idx, row in df.iterrows():
            text = f"Sample {idx}"
            
            if 'generation' in df.columns:
                text += f"<br>Generation: {int(row['generation'])}"
            
            if 'training' in df.columns:
                text += f"<br>Training: {row['training']:.4f}"
            
            if 'testing' in df.columns:
                text += f"<br>Validation: {row['testing']:.4f}"
            
            if 'size' in df.columns:
                text += f"<br>Size: {int(row['size'])}"
            
            texts.append(text)
        
        return texts
    
    def get_method_info(self) -> Dict:
        """
        Retorna informacion sobre el metodo aplicado
        
        Returns:
            Diccionario con informacion del metodo
        """
        if self.method is None:
            return {'method': None, 'applied': False}
        
        info = {
            'method': self.method,
            'applied': True,
            'n_components': self.n_components,
            'n_samples': self.reduced_data.shape[0] if self.reduced_data is not None else 0,
            'original_dimensions': self.original_data.shape[1] if self.original_data is not None else 0
        }
        
        # Informacion especifica del metodo
        if self.method == 'PCA' and self.model is not None:
            info['explained_variance'] = self.model.explained_variance_ratio_.tolist()
            info['total_variance_explained'] = sum(self.model.explained_variance_ratio_)
        
        elif self.method == 't-SNE' and self.model is not None:
            info['kl_divergence'] = self.model.kl_divergence_
            info['n_iter'] = self.model.n_iter_
        
        elif self.method == 'UMAP' and self.model is not None:
            info['n_neighbors'] = self.model.n_neighbors
            info['min_dist'] = self.model.min_dist
        
        return info
    
    def save_reduced_data(self, filepath: str) -> bool:
        """
        Guarda datos reducidos a CSV
        
        Args:
            filepath: Ruta del archivo de salida
            
        Returns:
            bool: True si se guardo exitosamente
        """
        df = self.get_reduced_dataframe()
        if df is None:
            print("Error: No data to save")
            return False
        
        try:
            df.to_csv(filepath, index=False)
            print(f"Data saved to {filepath}")
            return True
        except Exception as e:
            print(f"Error saving data: {e}")
            return False


# Funciones auxiliares

def compare_methods(data_matrix: np.ndarray, metadata: pd.DataFrame = None, 
                   n_components: int = 2) -> Dict[str, DimensionalityReduction]:
    """
    Compara los métodos de reducción
    
    Args:
        data_matrix: Datos de alta dimensión
        metadata: Metadata opcional
        n_components: Número de componentes
        
    Returns:
        Diccionario con instancias de cada método
    """
    results = {}
    
    methods = ['PCA', 't-SNE', 'UMAP', 'KernelPCA']
    
    for method in methods:
        print(f"\n=== Applying {method} ===")
        dr = DimensionalityReduction()
        
        if dr.prepare_data(data_matrix, metadata):
            dr.apply_method(method, n_components)
            results[method] = dr
        else:
            print(f"Failed to prepare data for {method}")
    
    return results

def create_comparison_plot(results: Dict[str, DimensionalityReduction], 
                          color_by: str = None) -> Optional[go.Figure]:
    """
    Crea figura comparativa de los metodos
    
    Args:
        results: Diccionario con resultados de cada metodo
        color_by: Columna para colorear
        
    Returns:
        Figura de Plotly con subplots
    """
    from plotly.subplots import make_subplots
    
    n_methods = len(results)
    if n_methods == 0:
        return None
    
    fig = make_subplots(
        rows=1, cols=n_methods,
        subplot_titles=[method for method in results.keys()],
        horizontal_spacing=0.1
    )
    
    for idx, (method, dr) in enumerate(results.items(), 1):
        df = dr.get_reduced_dataframe()
        if df is None:
            continue
        
        if color_by and color_by in df.columns:
            colors = df[color_by]
            colorscale = 'Viridis'
        else:
            colors = '#818cf8'
            colorscale = None
        
        fig.add_trace(
            go.Scatter(
                x=df['Component_1'],
                y=df['Component_2'],
                mode='markers',
                marker=dict(size=6, color=colors, colorscale=colorscale, opacity=0.7),
                showlegend=False
            ),
            row=1, col=idx
        )
    
    fig.update_layout(
        title='Dimensionality Reduction Methods Comparison',
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=400
    )
    
    return fig