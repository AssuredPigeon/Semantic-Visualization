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
        self.df_original = None  # DataFrame filtrado (para visualización)
        self.df_original_full = None  # 🔥 NUEVO: DataFrame completo (para evolución)
        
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
         
    def load_csv_data(self, csv_content: str, cols_active: list = None) -> Dict:
        """
        Carga y valida el archivo CSV con soporte para filtrado de columnas
        
        Args:
            csv_content: Contenido del CSV como string
            cols_active: Lista de 8 valores donde:
                        - 0 = columna desactivada
                        - N (6-13) = columna activa en posición N
                        Si es None, se detectan automáticamente TODAS las columnas
            
        Returns:
            Dict con resultado de la operación
        """
        try:
            # Leer CSV
            df = pd.read_csv(StringIO(csv_content))
            
            print(f"\n{'='*60}")
            print(f"📊 CSV LOADED")
            print(f"{'='*60}")
            print(f"   Rows: {df.shape[0]}")
            print(f"   Columns: {df.shape[1]}")
            print(f"   Column names: {list(df.columns)}")
            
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
            
            # 🔥 NUEVO: Guardar CSV COMPLETO antes de cualquier filtrado
            self.df_original_full = df.copy()
            print(f"   ✅ Full CSV backed up: {self.df_original_full.shape}")
            
            # Filtrar columnas según cols_active del usuario
            if cols_active is not None and isinstance(cols_active, list):
                print(f"\n🔧 APPLYING USER COLUMN FILTER (metadata only)")
                print(f"   cols_active array: {cols_active}")
                
                # ⚠️ PASO 1: DETECTAR Component 3 en el CSV COMPLETO (antes de filtrar)
                comp3_idx = None
                col_names_lower = [str(col).lower() for col in df.columns]
                
                print(f"\n🔍 SEARCHING for Component 3 in FULL CSV...")
                print(f"   Total columns available: {len(df.columns)}")
                print(f"   Column names: {df.columns.tolist()}")
                
                # Buscar Component 3 por nombre
                for i in range(3, min(len(df.columns), 15)):
                    name = col_names_lower[i]
                    if any(kw in name for kw in ['componente 3', 'component 3', 'comp 3', 'pc3', 'comp3']):
                        comp3_idx = i
                        print(f"   ✅ Component 3 FOUND at column {i}: '{df.columns[i]}'")
                        break
                
                # Si no encontró por nombre, buscar en posición 2 (después de Comp1 y Comp2)
                if comp3_idx is None and len(df.columns) > 2:
                    # Verificar si la columna 2 es numérica y NO es generación/etiqueta
                    col_2_name = col_names_lower[2]
                    if not any(kw in col_2_name for kw in ['generation', 'gen', 'etiqueta', 'label']):
                        try:
                            test_vals = pd.to_numeric(df.iloc[:10, 2], errors='coerce')
                            if test_vals.notna().sum() > 5 and test_vals.nunique() > 3:
                                comp3_idx = 2
                                print(f"   ✅ Component 3 DETECTED at position 2 (numeric column): '{df.columns[2]}'")
                        except:
                            pass
                
                if comp3_idx is None:
                    print(f"   ℹ️  Component 3 NOT FOUND - will use 2D mode")
                else:
                    print(f"   ✅ Component 3 detected - will use 3D mode")
                
                # ⚠️ PASO 2: Construir lista de columnas OBLIGATORIAS
                # Siempre incluir: Component 1, Component 2, Generation
                required_cols = [0, 1, 2]
                
                # Si existe Component 3, agregarlo a las columnas requeridas
                if comp3_idx is not None:
                    required_cols.append(comp3_idx)
                    print(f"   Required columns (with Comp 3): {required_cols}")
                else:
                    print(f"   Required columns (2D only): {required_cols}")
                
                # ⚠️ PASO 3: Agregar columnas OPCIONALES activas (metadata)
                optional_cols = []
                
                # 🔥 PASO 3.1: SIEMPRE incluir IsBest (columna 6) si existe
                isbest_col_idx = 6
                if isbest_col_idx < len(df.columns):
                    optional_cols.append(isbest_col_idx)
                    print(f"   ✅ IsBest (column {isbest_col_idx}) ALWAYS INCLUDED (required for evolution trace)")
                
                # 🔥 PASO 3.2: Agregar resto de columnas activas por el usuario
                for i, val in enumerate(cols_active):
                    if val != 0:  # Columna activa
                        col_idx = i + 6
                        
                        # Evitar duplicar IsBest si ya se agregó
                        if col_idx == isbest_col_idx:
                            continue
                        
                        if col_idx < len(df.columns):
                            optional_cols.append(col_idx)
                        else:
                            print(f"   ⚠️ Column {col_idx} out of range, skipping")
                
                print(f"   Optional metadata columns: {optional_cols}")
                
                # ⚠️ PASO 4: Combinar TODAS las columnas a mantener
                columns_to_keep = required_cols + optional_cols
                
                print(f"   📋 FINAL columns to keep: {columns_to_keep}")
                print(f"   📋 Column names to keep: {[df.columns[i] for i in columns_to_keep]}")
                
                # Filtrar DataFrame
                df_filtered = df.iloc[:, columns_to_keep].copy()
                
                print(f"   ✅ DataFrame filtered: {len(df_filtered.columns)} columns")
                print(f"   ✅ Filtered DF columns: {list(df_filtered.columns)}")
                
                # Actualizar cols_active con los índices REALES después del filtrado
                self.cols_active = [0] * 8
                
                for new_idx, old_idx in enumerate(optional_cols):
                    original_position = old_idx - 6
                    if 0 <= original_position < 8:
                        new_position = len(required_cols) + optional_cols.index(old_idx)
                        self.cols_active[original_position] = new_position
                
                print(f"   📋 Updated cols_active for filtered DF: {self.cols_active}")
                
                df = df_filtered
            else:
                print(f"\nℹ️  No column filter provided - detecting all columns automatically")
                self.cols_active = [0] * 8
            
            # Guardar datos originales (ahora es el DataFrame FILTRADO)
            self.raw_csv_data = csv_content
            self.df_original = df  # ← DataFrame filtrado (para visualización)
            
            # Detectar columnas activas (solo si no se proporcionó filtro específico)
            if cols_active is None:
                self._detect_active_columns(df)
            else:
                # Si el usuario proporcionó filtro, usar detección flexible
                print(f"\n🔍 Running flexible column detection on filtered DataFrame...")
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
            
            print(f"\n{'='*60}")
            print(f"✅ CSV PROCESSING COMPLETE")
            print(f"{'='*60}")
            print(f"   Mode: {mode}")
            print(f"   Generations: {stats.get('total_generations', 0)}")
            print(f"   Individuals: {stats.get('total_individuals', 0)}")
            print(f"{'='*60}\n")
            
            return {
                'success': True,
                'rows': len(df),
                'columns': len(df.columns),
                'column_names': df.columns.tolist(),
                'columns_used': df.columns.tolist(),
                'mode': mode,
                'generations': stats.get('total_generations', 0),
                'individuals': stats.get('total_individuals', 0),
                'has_test_data': stats.get('has_test_data', False),
                'has_size_data': stats.get('has_size_data', False),
                'message': f'CSV loaded successfully. Detected {mode} visualization mode.'
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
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
        print(f"Column names: {list(df.columns)}")
        
        # NO resetear configuración - respetar lo que ya viene
        # self.cols_active = [0, 0, 0, 0, 0, 0, 0, 0]
        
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
        
        # 🔥 CRÍTICO: Guardar información de evolución para uso posterior
        self.evolution_columns = evolution_cols
        print(f"\n  📋 Evolution columns saved: {evolution_cols}")
        
        # PASO 3: Detectar metadata (omitiendo componentes y evolución)
        skip_indices = [c[1] for c in component_cols]
        if generation_col is not None:
            skip_indices.append(generation_col)
        skip_indices.extend([v for v in evolution_cols.values() if v is not None])
        
        print("\n  Detecting metadata columns:")
        
        # 🔥 CRÍTICO: Iterar sobre TODAS las columnas del DataFrame filtrado
        for i, name in enumerate(col_names):
            if i in skip_indices:
                continue
            
            # IsBest / Best
            if any(kw in name for kw in ['isbest', 'is_best', 'best', 'gbest']):
                if self.cols_active[0] == 0:  # Solo actualizar si no estaba configurado
                    self.cols_active[0] = i
                print(f"    ✓ IsBest -> column {i} (cols_active[0] = {self.cols_active[0]})")
            
            # Training (sin normalizado)
            elif any(kw in name for kw in ['training', 'train', 'fitness']) and 'norm' not in name:
                if self.cols_active[1] == 0:
                    self.cols_active[1] = i
                print(f"    ✓ Training -> column {i} (cols_active[1] = {self.cols_active[1]})")
            
            # Training normalizado
            elif any(kw in name for kw in ['train_norm', 'training_norm', 'trainnorm', 'train normali']):
                if self.cols_active[2] == 0:
                    self.cols_active[2] = i
                print(f"    ✓ Training Normalized -> column {i}")
            
            # Testing (sin normalizado)
            elif any(kw in name for kw in ['test', 'validation', 'val']) and 'norm' not in name:
                if self.cols_active[3] == 0:
                    self.cols_active[3] = i
                print(f"    ✓ Testing -> column {i}")
            
            # Testing normalizado
            elif any(kw in name for kw in ['test_norm', 'validation_norm', 'testnorm', 'test normali']):
                if self.cols_active[4] == 0:
                    self.cols_active[4] = i
                print(f"    ✓ Testing Normalized -> column {i}")
            
            # Size (con soporte para español)
            elif any(kw in name for kw in ['size', 'tamaño', 'tamano']) and 'norm' not in name:
                if self.cols_active[5] == 0:
                    self.cols_active[5] = i
                print(f"    ✓ Size -> column {i}")
            
            # Size normalizado
            elif any(kw in name for kw in ['size_norm', 'sizenorm', 'tamaño norm', 'tamano norm']):
                if self.cols_active[6] == 0:
                    self.cols_active[6] = i
                print(f"    ✓ Size Normalized -> column {i}")
            
            # Expression (con soporte para español)
            elif any(kw in name for kw in ['expression', 'expresion', 'expresión', 'expr', 'tree', 'formula', 'symbolic', 'simbolica']):
                if self.cols_active[7] == 0:
                    self.cols_active[7] = i
                print(f"    ✓ Expression -> column {i}")
        
        print(f"\n  Final config: {self.cols_active}")
        print("=== DETECTION COMPLETE ===\n")
        
        # 🔥 VALIDACIÓN CRÍTICA: Verificar que IsBest fue detectada
        if self.cols_active[0] == 0:
            print("⚠️ WARNING: IsBest was NOT detected!")
            print("   Attempting fallback detection...")
            
            # Fallback: buscar cualquier columna con valores 0/1
            for i, name in enumerate(col_names):
                if i in skip_indices:
                    continue
                
                try:
                    test_col = pd.to_numeric(df.iloc[:, i], errors='coerce')
                    unique_vals = test_col.dropna().unique()
                    
                    # Si solo tiene valores 0 y 1, probablemente es IsBest
                    if len(unique_vals) == 2 and set(unique_vals).issubset({0, 1}):
                        self.cols_active[0] = i
                        print(f"   ✅ Found binary column at {i}: '{df.columns[i]}' - using as IsBest")
                        break
                except:
                    continue
            
            if self.cols_active[0] == 0:
                print("   ❌ Could not find IsBest column - evolution trace may not work")
                    
    def apply_dimensionality_reduction(self, method: str = 'pca', n_components: int = 3) -> Dict:
        """
        Aplica reducción de dimensionalidad a los datos
        
        Args:
            method: 'pca', 'tsne' o 'umap'
            n_components: Número de componentes (2 o 3)
            
        Returns:
            Dict con resultado de la operación
        """
        if not self.is_loaded:
            return {'success': False, 'error': 'No data loaded. Please upload a CSV first.'}
            
        if method.lower() == 'none':
            return self._restore_original_visualization()

        try:
            #Si ya hay un método aplicado, restaurar original primero
            if self.reduction_method is not None:
                print(f"⚠️ Previous method '{self.reduction_method}' detected")
                print("   Restoring original data before applying new method...")
                restore_result = self._restore_original_visualization()
                if not restore_result['success']:
                    print(f"   Warning: Could not restore original: {restore_result.get('error')}")
            
            # Extraer datos numéricos para reducción
            active_viz = self.viz_auto.get_active_visualization()
            
            if not active_viz:
                return {'success': False, 'error': 'No active visualization'}
            
            # Las columnas de metadata tienen muchas más features que solo los componentes visuales
            
            # Extraer todas las columnas numéricas excepto generación y componentes
            df = self.df_original
            
            # Identificar columnas a excluir
            exclude_keywords = ['generation', 'gen', 'component', 'comp', 'componente', 
                              'evolution', 'evol', 'etiqueta', 'label']
            
            # Seleccionar columnas numéricas que NO sean componentes/generación
            numeric_cols = []
            for i, col in enumerate(df.columns):
                col_lower = str(col).lower()
                
                # Saltar las primeras 3 columnas (comp1, comp2, gen)
                if i < 3:
                    continue
                
                # Saltar columnas que contienen keywords excluidos
                if any(kw in col_lower for kw in exclude_keywords):
                    continue
                
                # Verificar si es numérica
                try:
                    test_val = pd.to_numeric(df.iloc[:10, i], errors='coerce')
                    if test_val.notna().sum() > 5:
                        numeric_cols.append(i)
                except:
                    continue
            
            print(f"\n📊 Preparando datos para reducción de dimensionalidad:")
            print(f"   Columnas numéricas encontradas: {len(numeric_cols)}")
            
            # Si no hay suficientes columnas numéricas, usar las existentes
            if len(numeric_cols) < 2:
                print(f"   ⚠️ Pocas columnas numéricas, usando componentes actuales")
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
                # Construir matriz desde columnas numéricas del CSV
                print(f"   ✅ Usando columnas: {[df.columns[i] for i in numeric_cols[:10]]}")
                data_matrix = df.iloc[:, numeric_cols].values
                
                # Filtrar filas con NaN
                valid_rows = ~np.isnan(data_matrix).any(axis=1)
                data_matrix = data_matrix[valid_rows]
                
                print(f"   Dimensiones: {data_matrix.shape}")
            
            # Crear metadata DataFrame
            metadata = pd.DataFrame({
                'generation': active_viz.generations[:len(data_matrix)],
                'training': active_viz.train_values[:len(data_matrix)],
                'testing': active_viz.test_values[:len(data_matrix)],
                'size': active_viz.size_values[:len(data_matrix)],
                'is_best': active_viz.is_best_values[:len(data_matrix)]
            })
            
            # Inicializar reductor
            self.dim_reducer = DimensionalityReduction()
            
            # 🔧 CORRECCIÓN: Validar dimensiones antes de preparar
            if len(data_matrix) < 10:
                return {'success': False, 'error': f'Need at least 10 samples, got {len(data_matrix)}'}
            
            if data_matrix.shape[1] < 2:
                return {'success': False, 'error': f'Need at least 2 features, got {data_matrix.shape[1]}'}
            
            # Preparar datos
            if not self.dim_reducer.prepare_data(data_matrix, metadata, apply_scaling=True):
                return {'success': False, 'error': 'Failed to prepare data for reduction'}
            
            # Aplicar método
            method_lower = method.lower()
            reduced_data = None
            
            if method_lower == 'pca':
                reduced_data = self.dim_reducer.apply_pca(n_components=n_components)
            elif method_lower == 'tsne' or method_lower == 't-sne':
                reduced_data = self.dim_reducer.apply_tsne(n_components=n_components)
            elif method_lower == 'umap':
                reduced_data = self.dim_reducer.apply_umap(n_components=n_components)
            elif method_lower == 'kernelpca':
                reduced_data = self.dim_reducer.apply_kernelpca(n_components=n_components)
            else:
                return {'success': False, 'error': f'Unknown method: {method}'}
            
            if reduced_data is None:
                return {'success': False, 'error': f'Failed to apply {method}'}
            
            self.is_loaded = True
            self.is_processed = True

            self.reduction_method = method_lower

            # 🔧 CORRECCIÓN: Actualizar SOLO si las dimensiones coinciden
            if len(reduced_data) != len(active_viz.values):
                print(f"⚠️ Dimension mismatch: reduced={len(reduced_data)}, original={len(active_viz.values)}")
                print("   Reconstruyendo visualización con datos reducidos...")
                
                # Reconstruir arrays de visualización con las filas válidas
                valid_indices = np.where(~np.isnan(data_matrix).any(axis=1))[0]
                
                # Crear nuevos arrays con los datos reducidos
                new_values = reduced_data[:, 0].tolist()
                new_values2 = reduced_data[:, 1].tolist()
                new_values3 = reduced_data[:, 2].tolist() if n_components == 3 else [None] * len(reduced_data)
                
                # Actualizar solo las posiciones válidas
                for i, valid_idx in enumerate(valid_indices):
                    if valid_idx < len(active_viz.values):
                        active_viz.values[valid_idx] = new_values[i]
                        active_viz.values2[valid_idx] = new_values2[i]
                        if n_components == 3:
                            active_viz.values3[valid_idx] = new_values3[i]
            else:
                # ACTUALIZAR los valores en la visualización activa
                if n_components >= 2:
                    active_viz.values = reduced_data[:, 0].tolist()
                    active_viz.values2 = reduced_data[:, 1].tolist()

                if n_components == 3:
                    active_viz.values3 = reduced_data[:, 2].tolist()

            # Regenerar colores
            active_viz.colors = active_viz.generate_colors(active_viz.generations)

            # Actualizar modo si cambió
            if n_components == 3 and not self.viz_auto.is_3d():
                self.viz_auto.mode = '3D'
            elif n_components == 2 and self.viz_auto.is_3d():
                self.viz_auto.mode = '2D'

            # Calcular métricas de calidad
            quality_metrics = self.dim_reducer.compute_quality_metrics()

            return {
                'success': True,
                'method': method_lower,
                'components': n_components,
                'rows_processed': reduced_data.shape[0],
                'quality_metrics': quality_metrics,
                'message': f'{method.upper()} applied successfully'
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': f'Error applying reduction: {str(e)}'}
    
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
            
            active_viz.colors = active_viz.generate_colors(active_viz.generations)
            
            # ✅ El modo ya está establecido correctamente por el CSV - NO tocarlo
            current_mode = self.viz_auto.mode
            
            # Limpiar reductor
            self.dim_reducer = None
            self.reduction_method = None
            
            print(f"✅ Original CSV visualization restored")
            print(f"   Current mode (from CSV structure): {current_mode}")
            
            return {
                'success': True,
                'message': 'Original CSV data restored successfully',
                'mode': current_mode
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
    
    def get_convergence_data(self) -> Optional[Dict]:
        """
        Obtiene los datos de convergencia del módulo de estadísticas
        
        Returns:
            Dict con datos de convergencia o None si no hay datos
        """
        if not self.stats_module:
            print("❌ Statistics module not initialized")
            return None
        
        try:
            # 🔥 LLAMAR AL MÉTODO CORRECTO
            convergence_data = self.stats_module.get_convergence_data()
            
            if not convergence_data:
                print("❌ No convergence data returned from stats module")
                return None
            
            print(f"✅ Convergence data retrieved: {len(convergence_data.get('generation', []))} points")
            
            # ✅ Retornar con estructura esperada por frontend
            return {
                'success': True,
                'convergence_data': convergence_data
            }
            
        except Exception as e:
            print(f"❌ Error in get_convergence_data: {e}")
            import traceback
            traceback.print_exc()
            return None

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