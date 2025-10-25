#processor.py
"""
Enhanced Data Processor para GSGP Visualization
Integra detección automática 2D/3D, reducción de dimensionalidad y estadísticas
"""

import pandas as pd
import numpy as np
from io import StringIO
from typing import Dict, Optional, List, Tuple
import json

# Importar módulos de visualización
from visualization_auto import VisualizationAuto
from dimensionality_reduction import DimensionalityReduction
from statistics_module import GSGPStatistics


class EnhancedDataProcessor:
    """
    Procesador mejorado que integra:
    - Detección automática 2D/3D
    - Reducción de dimensionalidad (PCA, t-SNE, UMAP)
    - Estadísticas de convergencia/generalización
    - Visualización automática
    """
    
    def __init__(self):
        # Datos originales
        self.raw_csv_data = None
        self.df_original = None
        
        # Visualización automática (delega a 2D o 3D)
        self.viz_auto = VisualizationAuto()
        
        # Reducción de dimensionalidad
        self.dim_reducer = None
        self.reduction_method = None

        # Backup del estado original antes de reducción
        self.original_viz_state = None
        self.original_viz_backup = None
        
        # Estadísticas
        self.stats_module = None
        
        # Configuración de columnas
        self.cols_active = [0, 0, 0, 0, 0, 0, 0, 0]  # [isBest, train, trainNorm, test, testNorm, size, sizeNorm, expr]
        
        # Estado
        self.is_loaded = False
        self.is_processed = False
        
    def load_csv_data(self, csv_content: str) -> Dict:
        """
        Carga y valida el archivo CSV
        
        Args:
            csv_content: Contenido del CSV como string
            
        Returns:
            Dict con resultado de la operación
        """
        try:
            # Leer CSV
            df = pd.read_csv(StringIO(csv_content))
            
            # Validaciones básicas
            if df.shape[0] < 10:
                return {
                    'success': False, 
                    'error': f'CSV must have at least 10 rows, got {df.shape[0]}'
                }
            
            if df.shape[1] < 3:
                return {
                    'success': False, 
                    'error': f'CSV must have at least 3 columns (Comp1, Comp2, Generation), got {df.shape[1]}'
                }
            
            # Guardar datos originales
            self.raw_csv_data = csv_content
            self.df_original = df
            
            # Detectar columnas activas automáticamente
            self._detect_active_columns(df)
            
            # Procesar con VisualizationAuto (detecta 2D/3D)
            success = self.viz_auto.process_csv_data(df, self.cols_active)
            
            if not success:
                return {
                    'success': False,
                    'error': 'Failed to process CSV data'
                }
            
            # Inicializar módulo de estadísticas
            self.stats_module = GSGPStatistics(self.viz_auto)

            # Guardar backup del estado original
            self._backup_original_visualization()
            
            self.is_loaded = True
            self.is_processed = True
            
            # Obtener información del modo (2D/3D)
            mode = self.viz_auto.get_mode()
            stats = self.viz_auto.get_statistics()
            
            return {
                'success': True,
                'rows': len(df),
                'columns': len(df.columns),
                'column_names': df.columns.tolist(),
                'mode': mode,  # '2D' o '3D'
                'generations': stats.get('total_generations', 0),
                'individuals': stats.get('total_individuals', 0),
                'has_test_data': stats.get('has_test_data', False),
                'has_size_data': stats.get('has_size_data', False),
                'message': f'CSV loaded successfully. Detected {mode} visualization mode.'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error loading CSV: {str(e)}'
            }
        
    def _backup_original_visualization(self):
        """
        Guarda una copia del estado original de la visualización
        antes de aplicar cualquier reducción de dimensionalidad
        """
        import copy
        
        active_viz = self.viz_auto.get_active_visualization()
        
        if not active_viz:
            return
        
        # Guardar copia profunda de arrays críticos
        self.original_viz_backup = {
            'values': copy.deepcopy(active_viz.values),
            'values2': copy.deepcopy(active_viz.values2),
            'values3': copy.deepcopy(active_viz.values3) if hasattr(active_viz, 'values3') else None,
            'colors': copy.deepcopy(active_viz.colors),
            'mode': self.viz_auto.get_mode()
        }
        
        print("✅ Original visualization backed up")
    
    def _detect_active_columns(self, df: pd.DataFrame):
        """
        Detecta automáticamente las columnas activas del CSV
        FLEXIBLE: Funciona con cualquier orden de columnas
        """
        col_names = [str(col).lower() for col in df.columns]
        num_cols = len(col_names)
        
        print(f"\n=== INTELLIGENT COLUMN DETECTION ===")
        print(f"Total columns: {num_cols}")
        
        # Resetear configuración
        self.cols_active = [0, 0, 0, 0, 0, 0, 0, 0]
        
        # PASO 1: Identificar columnas especiales (componentes y generación)
        component_cols = []
        generation_col = None
        evolution_cols = {'evo1': None, 'evo2': None, 'gen2': None}
        
        for i, name in enumerate(col_names):
            # Componentes principales (1, 2, 3)
            if any(kw in name for kw in ['componente 1', 'component 1', 'comp 1', 'pc1']):
                component_cols.append(('comp1', i))
                print(f"  Component 1 -> column {i}")
            elif any(kw in name for kw in ['componente 2', 'component 2', 'comp 2', 'pc2']):
                component_cols.append(('comp2', i))
                print(f"  Component 2 -> column {i}")
            elif any(kw in name for kw in ['componente 3', 'component 3', 'comp 3', 'pc3']):
                component_cols.append(('comp3', i))
                print(f"  Component 3 -> column {i}")
            
            # Generación/Etiqueta principal
            elif any(kw in name for kw in ['etiqueta', 'generation', 'generacion', 'gen']) and 'generation 2' not in name and 'gen 2' not in name:
                if generation_col is None:  # Solo la primera
                    generation_col = i
                    print(f"  Generation -> column {i}")
            
            # Columnas de evolución
            elif 'evolution 1' in name or 'evolution1' in name:
                evolution_cols['evo1'] = i
                print(f"  Evolution 1 -> column {i}")
            elif 'evolution 2' in name or 'evolution2' in name:
                evolution_cols['evo2'] = i
                print(f"  Evolution 2 -> column {i}")
            elif 'generation 2' in name or 'generacion 2' in name or 'gen 2' in name:
                evolution_cols['gen2'] = i
                print(f"  Generation 2 -> column {i}")
        
        # PASO 2: Si no encontramos por nombre, usar posición
        if len(component_cols) < 2:
            print("  WARNING: Components not found by name, using position-based detection")
            component_cols = [('comp1', 0), ('comp2', 1)]
            if generation_col is None:
                generation_col = 2
            print(f"  Assuming: Comp1=0, Comp2=1, Generation=2")
        
        # Guardar información de evolución para uso posterior
        self.evolution_columns = evolution_cols
        
        # PASO 3: Detectar metadata (omitiendo componentes y evolución)
        skip_indices = [c[1] for c in component_cols]
        if generation_col is not None:
            skip_indices.append(generation_col)
        skip_indices.extend([v for v in evolution_cols.values() if v is not None])
        
        print("\n  Detecting metadata columns:")
        
        for i, name in enumerate(col_names):
            if i in skip_indices:
                continue
            
            # IsBest / Best
            if any(kw in name for kw in ['isbest', 'is_best', 'best', 'gbest']):
                self.cols_active[0] = i
                print(f"    ✓ IsBest -> column {i}")
            
            # Training (sin normalizado)
            elif any(kw in name for kw in ['training', 'train', 'fitness']) and 'norm' not in name:
                self.cols_active[1] = i
                print(f"    ✓ Training -> column {i}")
            
            # Training normalizado
            elif any(kw in name for kw in ['train_norm', 'training_norm', 'trainnorm', 'train normali']):
                self.cols_active[2] = i
                print(f"    ✓ Training Normalized -> column {i}")
            
            # Testing (sin normalizado)
            elif any(kw in name for kw in ['test', 'validation', 'val']) and 'norm' not in name:
                self.cols_active[3] = i
                print(f"    ✓ Testing -> column {i}")
            
            # Testing normalizado
            elif any(kw in name for kw in ['test_norm', 'validation_norm', 'testnorm', 'test normali']):
                self.cols_active[4] = i
                print(f"    ✓ Testing Normalized -> column {i}")
            
            # Size (con soporte para español)
            elif any(kw in name for kw in ['size', 'tamaño', 'tamano']) and 'norm' not in name:
                self.cols_active[5] = i
                print(f"    ✓ Size -> column {i}")
            
            # Size normalizado
            elif any(kw in name for kw in ['size_norm', 'sizenorm', 'tamaño norm', 'tamano norm']):
                self.cols_active[6] = i
                print(f"    ✓ Size Normalized -> column {i}")
            
            # Expression (con soporte para español)
            elif any(kw in name for kw in ['expression', 'expresion', 'expresión', 'expr', 'tree', 'formula', 'symbolic', 'simbolica']):
                self.cols_active[7] = i
                print(f"    ✓ Expression -> column {i}")
        
        print(f"\n  Final config: {self.cols_active}")
        print("=== DETECTION COMPLETE ===\n")
    
    def apply_dimensionality_reduction(self, method: str = 'pca', n_components: int = 3) -> Dict:
        """
        Aplica reducción de dimensionalidad a los datos
        
        FIXES APLICADOS:
        - Verificación robusta de estado al inicio
        - Validación de datos antes de cada paso
        - Preservación de estado después de operaciones exitosas
        - Manejo especial de errores para UMAP
        - Recuperación de estado en caso de fallo
        """
        
        # 🔥 VERIFICACIÓN CRÍTICA DE ESTADO AL INICIO
        print(f"\n{'='*60}")
        print(f"🔧 APPLY DIMENSIONALITY REDUCTION")
        print(f"{'='*60}")
        print(f"  Method requested: {method}")
        print(f"  n_components: {n_components}")
        print(f"\n  📋 State check:")
        print(f"    - is_loaded: {self.is_loaded}")
        print(f"    - is_processed: {self.is_processed}")
        print(f"    - has df_original: {self.df_original is not None}")
        print(f"    - has viz_auto: {self.viz_auto is not None}")
        print(f"    - current reduction_method: {self.reduction_method}")
        
        # Validación primaria
        if not self.is_loaded:
            print("❌ CRITICAL: Processor state is NOT loaded!")
            return {'success': False, 'error': 'No data loaded. Please upload a CSV first.'}
        
        # Validación del DataFrame
        if self.df_original is None:
            print("❌ CRITICAL: df_original is None despite is_loaded=True")
            print("   This indicates state corruption - server may have restarted")
            self.is_loaded = False
            return {
                'success': False, 
                'error': 'Data state corrupted. Please reload CSV file.',
                'hint': 'Server may have restarted after a crash'
            }
        
        # Validación de visualización activa
        active_viz = self.viz_auto.get_active_visualization()
        if not active_viz:
            print("❌ CRITICAL: No active visualization despite is_loaded=True")
            self.is_loaded = False
            return {
                'success': False, 
                'error': 'Visualization state lost. Please reload CSV file.',
                'hint': 'Internal state was corrupted'
            }
        
        print(f"\n  ✅ State validation PASSED")
        print(f"    - DataFrame shape: {self.df_original.shape}")
        print(f"    - Visualization points: {len(active_viz.values)}")
        print(f"    - Mode: {self.viz_auto.get_mode()}")
        print(f"{'='*60}\n")
        
        # Manejar restauración a original
        if method.lower() == 'none':
            return self._restore_original_visualization()

        try:
            # 🔥 VALIDACIÓN: Suficientes datos
            if len(active_viz.values) < 10:
                return {
                    'success': False, 
                    'error': f'Need at least 10 samples, got {len(active_viz.values)}'
                }
            
            # Si ya hay un método aplicado, restaurar original primero
            if self.reduction_method is not None:
                print(f"⚠️  Previous method '{self.reduction_method}' detected")
                print("   Restoring original data before applying new method...")
                restore_result = self._restore_original_visualization()
                if not restore_result['success']:
                    print(f"   ⚠️  Warning: Could not restore original: {restore_result.get('error')}")
                    # Intentar continuar de todas formas
            
            # Extraer columnas numéricas para reducción
            df = self.df_original
            
            # Identificar columnas a excluir
            exclude_keywords = ['generation', 'gen', 'component', 'comp', 'componente', 
                            'evolution', 'evol', 'etiqueta', 'label']
            
            numeric_cols = []
            for i, col in enumerate(df.columns):
                col_lower = str(col).lower()
                
                # Saltar primeras 3 columnas (comp1, comp2, gen)
                if i < 3:
                    continue
                
                # Saltar keywords excluidos
                if any(kw in col_lower for kw in exclude_keywords):
                    continue
                
                # Verificar si es numérica
                try:
                    test_val = pd.to_numeric(df.iloc[:10, i], errors='coerce')
                    if test_val.notna().sum() > 5:
                        numeric_cols.append(i)
                except:
                    continue
            
            print(f"📊 Preparing data for dimensionality reduction:")
            print(f"   Numeric columns found: {len(numeric_cols)}")
            
            # Construir matriz de datos
            if len(numeric_cols) < 2:
                print(f"   ⚠️  Few numeric columns, using current components")
                if self.viz_auto.is_3d():
                    data_matrix = np.column_stack([
                        active_viz.values,
                        active_viz.values2,
                        active_viz.values3
                    ])
                else:
                    data_matrix = np.column_stack([
                        active_viz.values,
                        active_viz.values2
                    ])
            else:
                print(f"   ✅ Using {len(numeric_cols)} numeric columns")
                if len(numeric_cols) > 10:
                    print(f"      First 10: {[df.columns[i] for i in numeric_cols[:10]]}")
                else:
                    print(f"      Columns: {[df.columns[i] for i in numeric_cols]}")
                
                data_matrix = df.iloc[:, numeric_cols].values
                
                # Filtrar filas con NaN
                valid_rows = ~np.isnan(data_matrix).any(axis=1)
                n_invalid = (~valid_rows).sum()
                
                if n_invalid > 0:
                    print(f"   ⚠️  Removing {n_invalid} rows with NaN values")
                    data_matrix = data_matrix[valid_rows]
                
                print(f"   Final dimensions: {data_matrix.shape}")
            
            # 🔥 VALIDACIÓN: Dimensiones suficientes
            if len(data_matrix) < 10:
                return {
                    'success': False, 
                    'error': f'Need at least 10 valid samples, got {len(data_matrix)}'
                }
            
            if data_matrix.shape[1] < 2:
                return {
                    'success': False, 
                    'error': f'Need at least 2 features, got {data_matrix.shape[1]}'
                }
            
            # Crear DataFrame de metadata
            metadata = pd.DataFrame({
                'generation': active_viz.generations[:len(data_matrix)],
                'training': active_viz.train_values[:len(data_matrix)],
                'testing': active_viz.test_values[:len(data_matrix)],
                'size': active_viz.size_values[:len(data_matrix)],
                'is_best': active_viz.is_best_values[:len(data_matrix)]
            })
            
            # Inicializar reductor
            self.dim_reducer = DimensionalityReduction()
            
            # Preparar datos
            print(f"\n📦 Preparing data for {method.upper()}...")
            if not self.dim_reducer.prepare_data(data_matrix, metadata, apply_scaling=True):
                return {'success': False, 'error': 'Failed to prepare data for reduction'}
            
            # 🔥 RE-VERIFICAR ESTADO ANTES DE APLICAR MÉTODO
            print(f"\n🔍 Pre-method state verification:")
            print(f"   is_loaded: {self.is_loaded}")
            print(f"   df_original exists: {self.df_original is not None}")
            print(f"   active_viz exists: {active_viz is not None}")
            
            if not self.is_loaded:
                return {
                    'success': False, 
                    'error': f'State lost before applying {method}. Server may have restarted.'
                }
            
            # Aplicar método de reducción
            method_lower = method.lower()
            reduced_data = None
            
            print(f"\n🔄 Applying {method_lower.upper()}...")

            if method_lower == 'pca':
                reduced_data = self.dim_reducer.apply_pca(n_components=n_components)
                
            elif method_lower == 'tsne' or method_lower == 't-sne':
                reduced_data = self.dim_reducer.apply_tsne(n_components=n_components)
                
            elif method_lower == 'umap':
                # 🔥 ADVERTENCIA ESPECIAL PARA UMAP
                n_samples = len(data_matrix)
                print(f"\n⚠️  WARNING: UMAP is computationally intensive")
                print(f"   Dataset size: {n_samples} samples")
                
                if n_samples > 2000:
                    print(f"   ⚠️  Large dataset - UMAP may be slow or fail")
                    print(f"   Recommendation: Use PCA for datasets > 2000 samples")
                
                try:
                    reduced_data = self.dim_reducer.apply_umap(n_components=n_components)
                    
                    if reduced_data is None:
                        return {
                            'success': False,
                            'error': 'UMAP failed to complete. Try PCA or t-SNE instead.',
                            'recommendation': 'PCA is recommended for this dataset size'
                        }
                        
                except TimeoutError as e:
                    print(f"❌ UMAP TIMEOUT: {e}")
                    return {
                        'success': False,
                        'error': 'UMAP timed out. Try PCA (instant) or t-SNE (slower but stable).',
                        'recommendation': 'Use PCA for large datasets'
                    }
                except MemoryError as e:
                    print(f"❌ UMAP MEMORY ERROR: {e}")
                    return {
                        'success': False,
                        'error': 'UMAP ran out of memory. Use PCA instead.',
                        'recommendation': 'PCA handles large datasets efficiently'
                    }
                except Exception as e:
                    print(f"❌ UMAP ERROR: {type(e).__name__}: {e}")
                    import traceback
                    traceback.print_exc()
                    return {
                        'success': False,
                        'error': f'UMAP failed: {str(e)}. Try PCA or t-SNE instead.',
                        'recommendation': 'PCA is the safest option'
                    }
                        
            elif method_lower == 'kernelpca':
                reduced_data = self.dim_reducer.apply_kernelpca(n_components=n_components)
                
            else:
                return {'success': False, 'error': f'Unknown method: {method}'}

            # Validar resultado
            if reduced_data is None:
                return {
                    'success': False, 
                    'error': f'Failed to apply {method}. Method returned None.',
                    'hint': 'Check server logs for details'
                }
            
            # 🔥 CRÍTICO: PRESERVAR ESTADO INMEDIATAMENTE
            print(f"\n✅ {method_lower.upper()} completed successfully")
            print(f"   Reduced data shape: {reduced_data.shape}")
            
            self.is_loaded = True
            self.is_processed = True
            self.reduction_method = method_lower
            
            print(f"\n💾 State preserved:")
            print(f"   is_loaded: {self.is_loaded}")
            print(f"   is_processed: {self.is_processed}")
            print(f"   reduction_method: {self.reduction_method}")

            # Actualizar visualización con datos reducidos
            print(f"\n🎨 Updating visualization...")
            
            if len(reduced_data) != len(active_viz.values):
                print(f"   ⚠️  Dimension mismatch detected:")
                print(f"      Reduced data: {len(reduced_data)} samples")
                print(f"      Original viz: {len(active_viz.values)} samples")
                print(f"   Reconstructing visualization with reduced data...")
                
                valid_indices = np.where(~np.isnan(data_matrix).any(axis=1))[0]
                
                # Actualizar solo posiciones válidas
                for i, valid_idx in enumerate(valid_indices):
                    if valid_idx < len(active_viz.values):
                        active_viz.values[valid_idx] = float(reduced_data[i, 0])
                        active_viz.values2[valid_idx] = float(reduced_data[i, 1])
                        if n_components == 3 and reduced_data.shape[1] >= 3:
                            active_viz.values3[valid_idx] = float(reduced_data[i, 2])
                
                print(f"   ✅ Visualization reconstructed")
            else:
                # Actualización directa
                if n_components >= 2:
                    active_viz.values = reduced_data[:, 0].tolist()
                    active_viz.values2 = reduced_data[:, 1].tolist()
                    print(f"   ✅ Updated X and Y coordinates")

                if n_components == 3 and reduced_data.shape[1] >= 3:
                    active_viz.values3 = reduced_data[:, 2].tolist()
                    print(f"   ✅ Updated Z coordinates (3D mode)")

            # Regenerar colores
            active_viz.colors = active_viz.generate_colors(active_viz.generations)
            print(f"   ✅ Colors regenerated")

            # Actualizar modo si cambió
            old_mode = self.viz_auto.get_mode()
            if n_components == 3 and not self.viz_auto.is_3d():
                self.viz_auto.mode = '3D'
                print(f"   ℹ️  Mode changed: 2D → 3D")
            elif n_components == 2 and self.viz_auto.is_3d():
                self.viz_auto.mode = '2D'
                print(f"   ℹ️  Mode changed: 3D → 2D")
            else:
                print(f"   ℹ️  Mode unchanged: {old_mode}")

            # Calcular métricas de calidad
            print(f"\n📈 Computing quality metrics...")
            try:
                quality_metrics = self.dim_reducer.compute_quality_metrics()
                print(f"   ✅ Quality metrics computed")
                
                if quality_metrics:
                    if 'trustworthiness' in quality_metrics:
                        print(f"      Trustworthiness: {quality_metrics['trustworthiness']:.3f}")
                    if 'cumulative_variance' in quality_metrics:
                        print(f"      Variance explained: {quality_metrics['cumulative_variance']:.3f}")
            except Exception as e:
                print(f"   ⚠️  Could not compute quality metrics: {e}")
                quality_metrics = {}

            print(f"\n{'='*60}")
            print(f"✅ DIMENSIONALITY REDUCTION COMPLETED SUCCESSFULLY")
            print(f"{'='*60}\n")

            return {
                'success': True,
                'method': method_lower,
                'components': n_components,
                'rows_processed': reduced_data.shape[0],
                'quality_metrics': quality_metrics,
                'message': f'{method.upper()} applied successfully',
                'mode': self.viz_auto.get_mode()
            }

        except TimeoutError as e:
            print(f"\n❌ TIMEOUT ERROR: {e}")
            return {'success': False, 'error': str(e)}
            
        except MemoryError as e:
            print(f"\n❌ MEMORY ERROR: {e}")
            return {
                'success': False, 
                'error': 'Insufficient memory. Try PCA or reduce dataset size.',
                'recommendation': 'PCA is memory-efficient for large datasets'
            }
            
        except Exception as e:
            print(f"\n{'='*60}")
            print(f"❌ EXCEPTION in apply_dimensionality_reduction:")
            print(f"{'='*60}")
            print(f"   Type: {type(e).__name__}")
            print(f"   Message: {str(e)}")
            print(f"{'='*60}")
            import traceback
            traceback.print_exc()
            print(f"{'='*60}\n")
            
            # 🔥 IMPORTANTE: NO cambiar is_loaded aquí - mantener el estado
            # Solo reportar el error sin corromper el estado
            
            return {
                'success': False, 
                'error': f'Error applying reduction: {str(e)}',
                'error_type': type(e).__name__,
                'hint': 'Check server console for detailed traceback'
            }

    def _restore_original_visualization(self) -> Dict:
        """
        Restaura la visualización al estado original del CSV
        sin reducción de dimensionalidad
        """
        if not self.original_viz_backup:
            return {
                'success': False, 
                'error': 'No original state to restore'
            }
        
        try:
            active_viz = self.viz_auto.get_active_visualization()
            
            if not active_viz:
                return {'success': False, 'error': 'No active visualization'}
            
            # Restaurar arrays originales
            active_viz.values = self.original_viz_backup['values'].copy()
            active_viz.values2 = self.original_viz_backup['values2'].copy()
            
            if self.original_viz_backup['values3'] is not None:
                active_viz.values3 = self.original_viz_backup['values3'].copy()
            
            #active_viz.colors = self.original_viz_backup['colors'].copy()
            active_viz.colors = active_viz.generate_colors(active_viz.generations)
            
            # Restaurar modo si cambió
            self.viz_auto.mode = self.original_viz_backup['mode']
            
            # Limpiar reductor
            self.dim_reducer = None
            self.reduction_method = None
            
            print("✅ Original CSV visualization restored")
            
            return {
                'success': True,
                'message': 'Original CSV data restored successfully',
                'mode': self.original_viz_backup['mode']
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': f'Error restoring: {str(e)}'}

    def get_visualization_data(self) -> Dict:
        """
        Obtiene datos para visualización en formato JSON
        
        Returns:
            Dict con datos de visualización por generación
        """
        if not self.is_processed:
            return {'success': False, 'error': 'No processed data available'}
        
        try:
            active_viz = self.viz_auto.get_active_visualization()
            
            if not active_viz:
                return {'success': False, 'error': 'No active visualization'}
            
            # Agrupar datos por generación
            generations_data = {}
            
            for i in range(len(active_viz.parsed_data)):
                gen = active_viz.generations[i]
                gen_key = self._format_generation_key(gen)
                
                if gen_key not in generations_data:
                    generations_data[gen_key] = {
                        'points': [],
                        'generation_number': float(gen) if gen is not None else -999,
                        'color': active_viz.colors[i] if i < len(active_viz.colors) else '#818cf8'
                    }
                
                # Construir punto - validar que values no sean None
                val1 = active_viz.values[i]
                val2 = active_viz.values2[i]
                
                if val1 is None or val2 is None:
                    continue  # Saltar puntos con coordenadas inválidas
                
                point = {
                    'x': float(val1),
                    'y': float(val2),
                    'id': int(active_viz.IDs[i])
                }
                
                # Agregar Z si es 3D
                if self.viz_auto.is_3d():
                    val3 = active_viz.values3[i]
                    if val3 is not None:
                        point['z'] = float(val3)
                    else:
                        continue  # Saltar si falta coordenada Z en 3D
                
                # Agregar metadata (con validación)
                if active_viz.train_values[i] is not None:
                    try:
                        point['training'] = float(active_viz.train_values[i])
                    except (ValueError, TypeError):
                        pass
                
                if active_viz.test_values[i] is not None:
                    try:
                        point['testing'] = float(active_viz.test_values[i])
                    except (ValueError, TypeError):
                        pass
                
                if active_viz.size_values[i] is not None:
                    try:
                        point['size'] = int(active_viz.size_values[i])
                    except (ValueError, TypeError):
                        pass
                
                if active_viz.is_best_values[i] is not None:
                    try:
                        point['is_best'] = bool(active_viz.is_best_values[i] == 1)
                    except (ValueError, TypeError):
                        point['is_best'] = False

                if active_viz.expressions[i] is not None and active_viz.expressions[i] != '':
                    point['expression'] = str(active_viz.expressions[i])

                generations_data[gen_key]['points'].append(point)
            
            return {
                'success': True,
                'mode': self.viz_auto.get_mode(),
                'generations': generations_data,
                'total_generations': active_viz.how_many_generations,
                'total_points': len(active_viz.IDs)
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': f'Error getting visualization data: {str(e)}'}
        
    def _format_generation_key(self, gen: float) -> str:
        """Formatea el número de generación como clave"""
        if gen == -1:
            return "Target Value"
        elif gen == -2:
            return "Initial Population"
        elif gen == -3:
            return "Random Trees"
        elif gen == -5:
            return "Best Individual"
        else:
            return f"Gen {int(gen)}"
    
    def get_statistics(self) -> Dict:
        """
        Obtiene estadísticas completas del proceso GSGP
        
        Returns:
            Dict con estadísticas de convergencia, generalización y complejidad
        """
        if not self.stats_module:
            return {'success': False, 'error': 'Statistics module not initialized'}
        
        try:
            stats = {}
            
            # Métricas de convergencia
            convergence = self.stats_module.get_convergence_metrics()
            if convergence:
                stats['convergence'] = convergence
            
            # Métricas de generalización
            generalization = self.stats_module.get_generalization_metrics()
            if generalization:
                stats['generalization'] = generalization
            
            # Métricas de complejidad
            complexity = self.stats_module.get_complexity_metrics()
            if complexity:
                stats['complexity'] = complexity
            
            # Información general
            viz_stats = self.viz_auto.get_statistics()
            stats['general'] = viz_stats
            
            return {
                'success': True,
                'statistics': stats
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Error computing statistics: {str(e)}'}
    
    def get_convergence_data(self) -> Dict:
        """
        Obtiene datos para el gráfico de convergencia
        
        Returns:
            Dict con datos de evolución del fitness
        """
        if not self.stats_module:
            return {'success': False, 'error': 'Statistics module not initialized'}
        
        try:
            evolution = self.stats_module.get_fitness_evolution()
            
            if not evolution:
                return {'success': False, 'error': 'No convergence data available'}
            
            return {
                'success': True,
                'convergence_data': evolution
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Error getting convergence data: {str(e)}'}
    
    def get_animated_figure_data(self) -> Dict:
        """
        Genera datos para figura animada de Plotly
        
        Returns:
            Dict con configuración de frames para animación
        """
        if not self.is_processed:
            return {'success': False, 'error': 'No processed data available'}
        
        try:
            active_viz = self.viz_auto.get_active_visualization()
            
            # Agrupar por generación
            gen_dict = {}
            for i, gen in enumerate(active_viz.generations):
                if gen < 0:
                    continue  # Saltar generaciones especiales por ahora
                
                if gen not in gen_dict:
                    gen_dict[gen] = []
                
                gen_dict[gen].append(i)
            
            # Crear frames
            frames = []
            sorted_gens = sorted(gen_dict.keys())
            
            for gen in sorted_gens:
                indices = gen_dict[gen]
                
                frame_data = {
                    'generation': int(gen),
                    'points': []
                }
                
                for idx in indices:
                    point = {
                        'x': float(active_viz.values[idx]),
                        'y': float(active_viz.values2[idx]),
                        'color': active_viz.colors[idx],
                        'text': self._generate_hover_text(active_viz, idx)
                    }
                    
                    if self.viz_auto.is_3d():
                        point['z'] = float(active_viz.values3[idx])
                    
                    frame_data['points'].append(point)
                
                frames.append(frame_data)
            
            return {
                'success': True,
                'mode': self.viz_auto.get_mode(),
                'frames': frames,
                'total_frames': len(frames)
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Error generating animation data: {str(e)}'}
    
    def _generate_hover_text(self, viz, idx: int) -> str:
        """Genera texto de hover para un punto"""
        gen = viz.generations[idx]
        
        if gen == -1:
            text = "Target Value"
        elif gen == -2:
            text = "Initial Population"
        elif gen == -3:
            text = "Random Trees"
        elif gen == -5:
            text = "Best Individual"
        else:
            text = f"Generation: {int(gen)}"
        
        if viz.train_values[idx] is not None:
            text += f"<br>Training: {viz.train_values[idx]:.4f}"
        
        if viz.test_values[idx] is not None:
            text += f"<br>Testing: {viz.test_values[idx]:.4f}"
        
        if viz.size_values[idx] is not None:
            text += f"<br>Size: {viz.size_values[idx]}"
        
        return text
    
    def change_color_map(self, color_map: str) -> Dict:
        """Cambia el mapa de colores"""
        try:
            self.viz_auto.update_color_map(color_map)
            return {'success': True, 'color_map': color_map}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def change_scale(self, scale_type: str) -> Dict:
        """Cambia la escala de visualización"""
        try:
            self.viz_auto.change_scale(scale_type)
            return {'success': True, 'scale': scale_type}
        except Exception as e:
            return {'success': False, 'error': str(e)}


# Instancia global
processor = EnhancedDataProcessor()