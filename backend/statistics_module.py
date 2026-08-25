#statistics_module.py
"""
Módulo de estadísticas para análisis de GSGP
Calcula métricas de convergencia, generalización, complejidad y diversidad
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from scipy.stats import pearsonr


class GSGPStatistics:
    """Clase para calcular y visualizar estadísticas del proceso GSGP"""
    
    def __init__(self, viz_instance):
        """
        Args:
            viz_instance: Instancia de VisualizationAuto con datos cargados
        """
        self.viz = viz_instance
        self.df = None
        self.stats_cache = {}
        print("\n=== GSGPStatistics Initialized ===")
        self._debug_viz_attributes()
        
    def _debug_viz_attributes(self):
        """Debug: Mostrar atributos disponibles de viz"""
        print("\n--- Available attributes in viz ---")
        print(f"Mode: {self.viz.get_mode()}")
        print(f"Is 2D: {self.viz.is_2d()}")
        print(f"Is 3D: {self.viz.is_3d()}")
        
        # Acceder a la visualización activa
        active_viz = self.viz.get_active_visualization()
        if active_viz:
            print(f"Active viz type: {type(active_viz).__name__}")
            for attr in ['generations', 'train_values', 'test_values', 'size_values', 
                        'is_best_values', 'IDs', 'how_many_generations']:
                if hasattr(active_viz, attr):
                    value = getattr(active_viz, attr)
                    if isinstance(value, (list, np.ndarray)):
                        print(f"  {attr}: {type(value).__name__} (length: {len(value)})")
                    else:
                        print(f"  {attr}: {value}")
        print("--- End of attributes ---\n")
        
    def _prepare_data(self):
        """Prepara el DataFrame para análisis estadístico"""
        if self.df is not None:
            return True
        
        print("\n=== Preparing Data ===")
        
        # Acceder a la visualización activa directamente
        active_viz = self.viz.get_active_visualization()
        
        if not active_viz:
            print(" ERROR: No active visualization found!")
            return False
        
        # 🔍 DEBUG: Mostrar qué datos tiene realmente active_viz
        print("\n CHECKING DATA AVAILABILITY:")
        data_status = {
            'generations': len(active_viz.generations) if hasattr(active_viz, 'generations') else 0,
            'train_values': len([t for t in active_viz.train_values if t is not None]) if hasattr(active_viz, 'train_values') else 0,
            'test_values': len([t for t in active_viz.test_values if t is not None]) if hasattr(active_viz, 'test_values') else 0,
            'size_values': len([s for s in active_viz.size_values if s is not None]) if hasattr(active_viz, 'size_values') else 0,
            'is_best_values': len([b for b in active_viz.is_best_values if b is not None]) if hasattr(active_viz, 'is_best_values') else 0
        }
        print(f" Available data counts: {data_status}")
        
        if data_status['train_values'] == 0:
            print(" WARNING: No training data found! Check cols_active in app.py")
            print(" TIP: Make sure cols_active maps to the correct CSV columns")
            print("   Example: cols_active = [6, 7, 8, 9, 10, 11, 12, 13]")
            print("            means: [IsBest, Train, TrainNorm, Test, TestNorm, Size, SizeNorm, Expr]")
        
        # Construir DataFrame desde los atributos de la visualización activa
        try:
            data_dict = {}
            
            # Acceso DIRECTO a atributos (ya validados que existen)
            required_attrs = {
                'generation': 'generations',
                'training': 'train_values',
                'component1': 'values',
                'component2': 'values2'
            }
            
            optional_attrs = {
                'testing': 'test_values',
                'size': 'size_values',
                'is_best': 'is_best_values',
                'component3': 'values3'  # Solo para 3D
            }
            
            # Extraer datos requeridos
            for target_name, attr_name in required_attrs.items():
                if hasattr(active_viz, attr_name):
                    value = getattr(active_viz, attr_name)
                    if value is not None and len(value) > 0:
                        data_dict[target_name] = value
                        print(f"✓ Found {target_name} as '{attr_name}' (length: {len(value)})")
            
            # Extraer datos opcionales
            for target_name, attr_name in optional_attrs.items():
                if hasattr(active_viz, attr_name):
                    value = getattr(active_viz, attr_name)
                    if value is not None and len(value) > 0:
                        data_dict[target_name] = value
                        print(f"✓ Found {target_name} as '{attr_name}' (length: {len(value)})")
            
            print(f"\nCollected columns: {list(data_dict.keys())}")
            
            # Verificar datos mínimos requeridos
            if 'generation' not in data_dict:
                print(" ERROR: No 'generation' data found!")
                return False
                
            if 'training' not in data_dict:
                print(" WARNING: No 'training' data found!")
                # No crear datos dummy - simplemente continuar sin training
            
            # Verificar que todas las listas tengan la misma longitud
            lengths = {k: len(v) for k, v in data_dict.items()}
            print(f"Data lengths: {lengths}")
            
            if len(set(lengths.values())) > 1:
                print(" WARNING: Different data lengths detected!")
                min_length = min(lengths.values())
                print(f"   Truncating all to minimum length: {min_length}")
                for key in data_dict:
                    data_dict[key] = data_dict[key][:min_length]
            
            # Crear DataFrame
            self.df = pd.DataFrame(data_dict)
            print(f"\n✓ DataFrame created with shape: {self.df.shape}")
            print(f"  Columns: {list(self.df.columns)}")
            
            # Filtrar solo generaciones válidas (>= 0)
            if 'generation' in self.df.columns:
                original_len = len(self.df)
                self.df = self.df[self.df['generation'] >= 0]
                filtered_count = original_len - len(self.df)
                if filtered_count > 0:
                    print(f"  Filtered {filtered_count} special items (negative generations)")
            
            print("=== Data Preparation Complete ===\n")
            return True
            
        except Exception as e:
            print(f" ERROR in _prepare_data: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    # ========== CONVERGENCIA ==========
    
    def get_fitness_evolution(self):
        """Devuelve evolución del fitness por generación"""
        if not self._prepare_data():
            return None
        
        if 'fitness_evolution' in self.stats_cache:
            return self.stats_cache['fitness_evolution']
        
        if self.df is None or 'training' not in self.df.columns:
            print(" Cannot get fitness evolution: missing training data")
            return None
        
        try:
            grouped = self.df.groupby('generation')['training'].agg([
                ('best_fitness', 'min'),
                ('mean_fitness', 'mean'),
                ('worst_fitness', 'max')
            ]).reset_index()
            
            result = {
                'generation': grouped['generation'].tolist(),
                'best_fitness': grouped['best_fitness'].tolist(),
                'mean_fitness': grouped['mean_fitness'].tolist(),
                'worst_fitness': grouped['worst_fitness'].tolist()
            }
            
            print(f"✓ Fitness evolution: {len(result['generation'])} generations")
            self.stats_cache['fitness_evolution'] = result
            return result
        except Exception as e:
            print(f" Error in get_fitness_evolution: {e}")
            return None
    
    def get_convergence_metrics(self):
        """Calcula métricas de convergencia"""
        evolution = self.get_fitness_evolution()
        if not evolution:
            return None
        
        try:
            best_fitness_values = np.array(evolution['best_fitness'])
            generations = np.array(evolution['generation'])
            
            best_gen_idx = np.argmin(best_fitness_values)
            best_generation = generations[best_gen_idx]
            stagnation = len(generations) - best_gen_idx - 1

            # DEBUG: Mostrar detalles de convergencia
            print(f"\n CONVERGENCE DEBUG:")
            print(f"   Total generations: {len(generations)}")
            print(f"   Best gen index: {best_gen_idx}")
            print(f"   Best generation value: {best_generation}")
            print(f"   Stagnation = {len(generations)} - {best_gen_idx} - 1 = {stagnation}")
            print(f"   Generations list: {generations.tolist()}")

            initial_fitness = best_fitness_values[0]
            final_fitness = best_fitness_values[-1]
            
            if initial_fitness > 0:
                convergence_rate = (initial_fitness - final_fitness) / initial_fitness
            else:
                convergence_rate = 0.0
            
            return {
                'best_generation': int(best_generation),
                'generations_no_improvement': int(stagnation),
                'convergence_rate': float(convergence_rate)
            }
        except Exception as e:
            print(f" Error in get_convergence_metrics: {e}")
            return None
            
    def get_convergence_data(self):
        """
        Obtiene datos para el gráfico de convergencia en formato para frontend
        
        Returns:
            Dict con datos de convergencia o None si no hay datos
        """
        evolution = self.get_fitness_evolution()
        if not evolution:
            print("❌ No fitness evolution data available")
            return None
        
        try:
            # Obtener datos de entrenamiento
            best_fitness_train = evolution['best_fitness']
            mean_fitness_train = evolution['mean_fitness']
            generations = evolution['generation']
            
            # Intentar obtener datos de testing
            best_fitness_test = None
            train_test_evolution = self.get_train_test_evolution()
            if train_test_evolution:
                best_fitness_test = train_test_evolution['test_fitness']
            
            print(f"✅ Convergence data prepared: {len(generations)} generations")
            
            return {
                'generation': generations,
                'best_fitness': best_fitness_train,  # ← Nombre antiguo (compatibilidad)
                'best_fitness_train': best_fitness_train,  # ← Nombre nuevo
                'mean_fitness': mean_fitness_train,  # ← Nombre antiguo
                'mean_fitness_train': mean_fitness_train,  # ← Nombre nuevo
                'best_fitness_test': best_fitness_test
            }
            
        except Exception as e:
            print(f"❌ Error in get_convergence_data: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    # ========== GENERALIZACIÓN ==========
    
    def get_train_test_evolution(self):
        """Evolución de fitness de entrenamiento vs validación"""
        if not self._prepare_data():
            return None
        
        if 'train_test_evolution' in self.stats_cache:
            return self.stats_cache['train_test_evolution']
        
        if self.df is None:
            return None
        
        has_train = 'training' in self.df.columns
        has_test = 'testing' in self.df.columns
        
        if not (has_train and has_test):
            print(f" Missing data: training={has_train}, testing={has_test}")
            return None
        
        try:
            grouped = self.df.groupby('generation').agg({
                'training': 'min',
                'testing': 'min'
            }).reset_index()
            
            result = {
                'generation': grouped['generation'].tolist(),
                'train_fitness': grouped['training'].tolist(),
                'test_fitness': grouped['testing'].tolist()
            }
            
            self.stats_cache['train_test_evolution'] = result
            return result
        except Exception as e:
            print(f" Error in get_train_test_evolution: {e}")
            return None
    
    def get_generalization_metrics(self):
            """Calcula métricas de generalización"""
            evolution = self.get_train_test_evolution()
            if not evolution:
                return None
            
            try:
                train_fitness = np.array(evolution['train_fitness'])
                test_fitness = np.array(evolution['test_fitness'])
                
                # 🔧 DETECCIÓN DE ESCALAS DIFERENTES
                train_range = train_fitness.max() - train_fitness.min()
                test_range = test_fitness.max() - test_fitness.min()
                train_mean = train_fitness.mean()
                test_mean = test_fitness.mean()
                
                # Si las medias difieren en >10x, las métricas están en escalas diferentes
                scale_ratio = max(train_mean, test_mean) / (min(train_mean, test_mean) + 1e-10)
                
                if scale_ratio > 10:
                    print(f"⚠️ Different scales detected (ratio: {scale_ratio:.1f}x)")
                    print(f"   Train: mean={train_mean:.2f}, range=[{train_fitness.min():.2f}, {train_fitness.max():.2f}]")
                    print(f"   Test:  mean={test_mean:.2f}, range=[{test_fitness.min():.2f}, {test_fitness.max():.2f}]")
                    print("   → Using correlation-based comparison instead of direct gap")
                    
                    # MÉTODO ALTERNATIVO: Usar correlación de rangos normalizados
                    # Normalizar ambos a [0, 1]
                    train_norm = (train_fitness - train_fitness.min()) / (train_range + 1e-10)
                    test_norm = (test_fitness - test_fitness.min()) / (test_range + 1e-10)
                    
                    # Calcular gap sobre valores NORMALIZADOS
                    best_train_idx = np.argmin(train_norm)
                    best_train_norm = train_norm[best_train_idx]
                    corresponding_test_norm = test_norm[best_train_idx]
                    
                    # Gap = diferencia absoluta entre posiciones normalizadas
                    gap = abs(corresponding_test_norm - best_train_norm)
                    
                    print(f"   Normalized gap: {gap:.4f}")
                    print(f"   Best train (norm): {best_train_norm:.4f}, Corresponding test (norm): {corresponding_test_norm:.4f}")
                    
                else:
                    # Escalas similares, usar gap relativo tradicional
                    print("Similar scales detected, using relative gap")
                    best_train_idx = np.argmin(train_fitness)
                    best_train = train_fitness[best_train_idx]
                    corresponding_test = test_fitness[best_train_idx]
                    
                    # Gap relativo = |test - train| / |train|
                    gap = abs(corresponding_test - best_train) / (abs(best_train) + 1e-10)
                
                # Threshold más permisivo para escalas diferentes
                overfitting_threshold = 0.20 if scale_ratio > 10 else 0.15
                overfitting = gap > overfitting_threshold
                
                # Retornar valores reales (no normalizados) para mostrar al usuario
                best_test = np.min(test_fitness)
                best_train = np.min(train_fitness)
                
                return {
                    'best_test_fitness': float(best_test),
                    'best_train_fitness': float(best_train),
                    'generalization_gap': float(gap),
                    'overfitting_detected': bool(overfitting),
                    'scale_ratio': float(scale_ratio),
                    'different_scales': bool(scale_ratio > 10)
                }
            except Exception as e:
                print(f" Error in get_generalization_metrics: {e}")
                import traceback
                traceback.print_exc()
                return None
             
    # ========== COMPLEJIDAD ==========
    
    def get_size_evolution(self):
        """Evolución del tamaño de modelos"""
        if not self._prepare_data():
            return None
        
        if 'size_evolution' in self.stats_cache:
            return self.stats_cache['size_evolution']
        
        if self.df is None or 'size' not in self.df.columns:
            print(" No size data available")
            return None
        
        try:
            grouped = self.df.groupby('generation')['size'].agg([
                ('mean_size', 'mean'),
                ('min_size', 'min'),
                ('max_size', 'max')
            ]).reset_index()
            
            if 'is_best' in self.df.columns:
                best_models = self.df[self.df['is_best'] == 1.0]
                if len(best_models) > 0:
                    best_sizes = best_models.groupby('generation')['size'].first().reset_index()
                    grouped = grouped.merge(best_sizes, on='generation', how='left')
                    grouped.rename(columns={'size': 'best_size'}, inplace=True)
            
            result = {
                'generation': grouped['generation'].tolist(),
                'mean_size': grouped['mean_size'].tolist(),
                'min_size': grouped['min_size'].tolist(),
                'max_size': grouped['max_size'].tolist()
            }
            
            if 'best_size' in grouped.columns:
                result['best_size'] = grouped['best_size'].tolist()
            
            self.stats_cache['size_evolution'] = result
            return result
        except Exception as e:
            print(f" Error in get_size_evolution: {e}")
            return None
    
    def get_size_fitness_correlation(self):
        """Datos para scatter plot: tamaño vs fitness"""
        if not self._prepare_data():
            return None
        
        if self.df is None:
            return None
        
        has_size = 'size' in self.df.columns
        has_fitness = 'training' in self.df.columns
        
        if not (has_size and has_fitness):
            return None
        
        try:
            if 'is_best' in self.df.columns:
                data = self.df[self.df['is_best'] == 1.0].copy()
            else:
                idx = self.df.groupby('generation')['training'].idxmin()
                data = self.df.loc[idx].copy()
            
            return {
                'size': data['size'].tolist(),
                'fitness': data['training'].tolist(),
                'generation': data['generation'].tolist()
            }
        except Exception as e:
            print(f" Error in get_size_fitness_correlation: {e}")
            return None
    
    def get_complexity_metrics(self):
        """Métricas de complejidad de modelos"""
        if not self._prepare_data():
            return None
        
        if self.df is None or 'size' not in self.df.columns:
            return None
        
        try:
            sizes = self.df['size'].dropna()
            
            best_model_size = None
            if 'is_best' in self.df.columns:
                best_models = self.df[self.df['is_best'] == 1.0]
                if len(best_models) > 0:
                    best_model_size = best_models.iloc[-1]['size']
            
            correlation = None
            if 'training' in self.df.columns:
                corr_data = self.get_size_fitness_correlation()
                if corr_data and len(corr_data['size']) > 1:
                    try:
                        correlation, _ = pearsonr(corr_data['size'], corr_data['fitness'])
                    except:
                        pass
            
            return {
                'min_size': float(sizes.min()),
                'max_size': float(sizes.max()),
                'mean_size': float(sizes.mean()),
                'std_size': float(sizes.std()),
                'best_model_size': float(best_model_size) if best_model_size else None,
                'size_fitness_correlation': float(correlation) if correlation else None
            }
        except Exception as e:
            print(f" Error in get_complexity_metrics: {e}")
            return None

    # ========== DIVERSIDAD Y CENTROIDE ==========
    
    def get_diversity_per_generation(self):
        """
        Calcula diversidad semántica por generación.
        Usa la desviación estándar del fitness como proxy de diversidad poblacional.
        
        Returns:
            Dict con generation y diversity lists, o None
        """
        if not self._prepare_data():
            return None
        
        if self.df is None or 'training' not in self.df.columns:
            return None
        
        try:
            grouped = self.df.groupby('generation')['training'].std().reset_index()
            grouped.columns = ['generation', 'diversity']
            
            # Normalizar a [0, 1]
            max_div = grouped['diversity'].max()
            if max_div > 0:
                grouped['diversity'] = grouped['diversity'] / max_div
            
            result = {
                'generation': grouped['generation'].tolist(),
                'diversity': [round(d, 4) for d in grouped['diversity'].tolist()]
            }
            
            print(f"✓ Diversity calculated: {len(result['generation'])} generations")
            return result
        except Exception as e:
            print(f" Error in get_diversity_per_generation: {e}")
            return None
    
    def get_centroid_shift_per_generation(self):
        """
        Calcula el desplazamiento del centroide por generación.
        Mide cuánto se mueve el centro de la población en el espacio semántico
        entre generaciones consecutivas.
        
        Returns:
            Dict con generation y centroid_shift lists, o None
        """
        if not self._prepare_data():
            return None
        
        if self.df is None or 'component1' not in self.df.columns or 'component2' not in self.df.columns:
            return None
        
        try:
            components = ['component1', 'component2']
            if 'component3' in self.df.columns:
                components.append('component3')
            
            # Calcular centroide por generación
            centroids = self.df.groupby('generation')[components].mean().reset_index()
            centroids = centroids.sort_values('generation').reset_index(drop=True)
            
            # Calcular distancia euclidiana entre centroides consecutivos
            shifts = [0.0]  # Primera generación = 0
            for i in range(1, len(centroids)):
                prev = centroids.iloc[i - 1][components].values.astype(float)
                curr = centroids.iloc[i][components].values.astype(float)
                dist = np.sqrt(np.sum((curr - prev) ** 2))
                shifts.append(float(dist))
            
            # Normalizar a [0, 1]
            max_shift = max(shifts) if max(shifts) > 0 else 1.0
            shifts_normalized = [round(s / max_shift, 4) for s in shifts]
            
            result = {
                'generation': centroids['generation'].tolist(),
                'centroid_shift': shifts_normalized
            }
            
            print(f"✓ Centroid shift calculated: {len(result['generation'])} generations")
            return result
        except Exception as e:
            print(f" Error in get_centroid_shift_per_generation: {e}")
            return None
    
    def get_full_metrics_for_interpretation(self):
        """
        Agrega todas las métricas necesarias para el pipeline de interpretación LLM.
        
        Returns:
            Dict con metrics (generation, rmse_best, rmse_mean, diversity, centroid_shift)
            y summary stats, o None
        """
        try:
            evolution = self.get_fitness_evolution()
            if not evolution:
                return None
            
            generations = evolution['generation']
            rmse_best = [round(v, 4) for v in evolution['best_fitness']]
            rmse_mean = [round(v, 4) for v in evolution['mean_fitness']]
            
            # Diversidad
            diversity_data = self.get_diversity_per_generation()
            diversity = diversity_data['diversity'] if diversity_data else [0.0] * len(generations)
            
            # Centroid shift
            centroid_data = self.get_centroid_shift_per_generation()
            centroid_shift = centroid_data['centroid_shift'] if centroid_data else [0.0] * len(generations)
            
            # Asegurar misma longitud
            min_len = min(len(generations), len(rmse_best), len(rmse_mean), 
                         len(diversity), len(centroid_shift))
            
            metrics = {
                'generation': generations[:min_len],
                'rmse_best': rmse_best[:min_len],
                'rmse_mean': rmse_mean[:min_len],
                'diversity': diversity[:min_len],
                'centroid_shift': centroid_shift[:min_len]
            }
            
            # Métricas resumen
            convergence = self.get_convergence_metrics()
            generalization = self.get_generalization_metrics()
            complexity = self.get_complexity_metrics()
            
            summary = {
                'convergence': convergence,
                'generalization': generalization,
                'complexity': complexity
            }
            
            print(f"✓ Full metrics for interpretation: {min_len} generations")
            return {
                'success': True,
                'metrics': metrics,
                'summary': summary
            }
        except Exception as e:
            print(f" Error in get_full_metrics_for_interpretation: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    # ========== VISUALIZACIONES ==========
    
    def create_convergence_chart(self):
        """Crea gráfica de convergencia"""
        evolution = self.get_fitness_evolution()
        if not evolution:
            print("❌ Cannot create convergence chart: no evolution data")
            return None
        
        try:
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=evolution['generation'],
                y=evolution['best_fitness'],
                mode='lines+markers',
                name='Best Fitness',
                line=dict(color='#10b981', width=3),
                marker=dict(size=6),
                hovertemplate='<b>Gen %{x}</b><br>Fitness: %{y:.4f}<extra></extra>'
            ))
            
            fig.add_trace(go.Scatter(
                x=evolution['generation'],
                y=evolution['mean_fitness'],
                mode='lines',
                name='Mean Fitness',
                line=dict(color='#818cf8', width=2, dash='dash'),
                opacity=0.6,
                hovertemplate='<b>Gen %{x}</b><br>Mean: %{y:.4f}<extra></extra>'
            ))
            
            fig.update_layout(
                title="Fitness Convergence",
                xaxis_title="Generation",
                yaxis_title="Fitness",
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                hovermode='x unified',
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            
            print("✓ Convergence chart created successfully")
            return fig
        except Exception as e:
            print(f"❌ Error creating convergence chart: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def create_generalization_chart(self):
        """Crea gráfica de generalización"""
        evolution = self.get_train_test_evolution()
        if not evolution:
            return None
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=evolution['generation'],
            y=evolution['train_fitness'],
            mode='lines+markers',
            name='Training',
            line=dict(color='#10b981', width=2),
            marker=dict(size=5)
        ))
        
        fig.add_trace(go.Scatter(
            x=evolution['generation'],
            y=evolution['test_fitness'],
            mode='lines+markers',
            name='Validation',
            line=dict(color='#f59e0b', width=2),
            marker=dict(size=5),
            fill='tonexty',
            fillcolor='rgba(245, 158, 11, 0.1)'
        ))
        
        fig.update_layout(
            title="Training vs Validation Fitness",
            xaxis_title="Generation",
            yaxis_title="Fitness",
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            hovermode='x unified'
        )
        
        return fig
    
    def create_size_evolution_chart(self):
        """Crea gráfica de evolución del tamaño"""
        evolution = self.get_size_evolution()
        if not evolution:
            return None
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=evolution['generation'],
            y=evolution['mean_size'],
            mode='lines',
            name='Mean Size',
            line=dict(color='#818cf8', width=2),
            fill='tozeroy',
            fillcolor='rgba(129, 140, 248, 0.2)'
        ))
        
        if 'best_size' in evolution:
            fig.add_trace(go.Scatter(
                x=evolution['generation'],
                y=evolution['best_size'],
                mode='markers',
                name='Best Model',
                marker=dict(color='#10b981', size=8, symbol='star')
            ))
        
        fig.update_layout(
            title="Model Size Evolution",
            xaxis_title="Generation",
            yaxis_title="Size (nodes)",
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            hovermode='x unified'
        )
        
        return fig
    
    def create_size_fitness_scatter(self):
        """Crea scatter plot de tamaño vs fitness"""
        data = self.get_size_fitness_correlation()
        if not data:
            return None
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=data['size'],
            y=data['fitness'],
            mode='markers',
            marker=dict(
                size=10,
                color=data['generation'],
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title="Generation"),
                opacity=0.7
            ),
            text=[f"Gen: {g}" for g in data['generation']],
            hovertemplate='<b>Size:</b> %{x}<br><b>Fitness:</b> %{y:.4f}<br>%{text}<extra></extra>'
        ))
        
        fig.update_layout(
            title="Size vs Fitness Relationship",
            xaxis_title="Model Size (nodes)",
            yaxis_title="Fitness",
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        
        return fig