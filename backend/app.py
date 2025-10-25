#app.py
"""
Enhanced Flask Application para GSGP Visualization
Integra procesamiento mejorado con visualización 2D/3D automática
"""

import time
from processor import processor
from flask import Flask, jsonify, render_template, request
import os
import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler
import umap
from werkzeug.serving import WSGIRequestHandler

# Definir rutas absolutas
template_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'static', 'templates')
static_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)

# ========== RUTAS DE PÁGINAS ==========

@app.route('/')
def index():
    """Página de bienvenida"""
    return render_template('index.html')

@app.route('/visualization')
def visualization():
    """Página de visualización principal"""
    return render_template('visualization.html')


# ========== RUTAS DE API ==========

@app.route('/upload', methods=['POST'])
def upload_file():
    """
    Procesa el archivo CSV cargado
    Detecta automáticamente modo 2D/3D y columnas activas
    """
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'error': 'Please upload a CSV file'})
        
        # Leer contenido del archivo
        file_content = file.read().decode('utf-8')
        
        # Cargar y validar datos con procesador mejorado
        result = processor.load_csv_data(file_content)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Upload error: {str(e)}'})


@app.route('/process', methods=['POST'])
def process_data():
    """
    Aplica reducción de dimensionalidad
    Métodos disponibles: PCA, t-SNE, UMAP
    """
    try:
        data = request.get_json()
        method = data.get('method', 'pca').lower()
        n_components = data.get('n_components', 3)
        
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded. Please upload a CSV first.'})
        
        # Aplicar reducción de dimensionalidad
        result = processor.apply_dimensionality_reduction(
            method=method,
            n_components=n_components
        )
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Processing error: {str(e)}'})


@app.route('/visualize')
def get_visualization_data():
    """
    Obtiene datos de visualización agrupados por generación
    Formato: { generations: { "Gen 1": [points], "Gen 2": [points], ... } }
    """
    try:
        result = processor.get_visualization_data()
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Visualization error: {str(e)}'})


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """
    Obtiene estadísticas completas del proceso GSGP:
    - Convergencia (mejor generación, estancamiento)
    - Generalización (gap train-test, overfitting)
    - Complejidad (tamaño modelos, correlación)
    """
    try:
        result = processor.get_statistics()
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Statistics error: {str(e)}'})


@app.route('/api/convergence', methods=['GET'])
def get_convergence():
    """
    Obtiene datos para el gráfico de convergencia
    Formato: { generation: [...], best_fitness: [...], mean_fitness: [...] }
    """
    try:
        result = processor.get_convergence_data()
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Convergence error: {str(e)}'})

@app.route('/api/evolution', methods=['GET'])
def get_evolution():
    """
    Obtiene datos para el trace de evolución de la mejor solución
    CORREGIDO: Usa datos reducidos si hay un método activo
    """
    try:
        
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded'})
        
        active_viz = processor.viz_auto.get_active_visualization()
        
        if not active_viz:
            return jsonify({'success': False, 'error': 'No active visualization'})
        
        # 🔧 CORRECCIÓN: Verificar si hay método de reducción activo
        if processor.reduction_method:
            print(f"   ✓ Using reduced data from {processor.reduction_method.upper()}")
            
            # Buscar columnas de evolución en el CSV ORIGINAL
            df = processor.df_original
            col_names_lower = [str(col).lower().strip() for col in df.columns]
            
            evo1_idx = None
            evo2_idx = None
            evo3_idx = None
            gen2_idx = None
            
            for i, name in enumerate(col_names_lower):
                if 'evolution 1' in name or 'evolution1' in name or 'evol 1' in name:
                    evo1_idx = i
                elif 'evolution 2' in name or 'evolution2' in name or 'evol 2' in name:
                    evo2_idx = i
                elif 'evolution 3' in name or 'evolution3' in name or 'evol 3' in name:
                    evo3_idx = i
                elif 'generation 2' in name or 'generacion 2' in name or 'gen 2' in name:
                    gen2_idx = i
            
            # Fallback: columnas por posición
            if evo1_idx is None and len(df.columns) > 3:
                evo1_idx = 3
            if evo2_idx is None and len(df.columns) > 4:
                evo2_idx = 4
            if gen2_idx is None and len(df.columns) > 5:
                gen2_idx = 5

            # Fallback para Evolution 3 si estamos en modo 3D  # ✅ TODO ESTE BLOQUE ES NUEVO
            if processor.viz_auto.is_3d() and evo3_idx is None:
                # Intentar usar la misma lógica que Component 3
                if len(df.columns) > 6:
                    # Buscar en columnas posteriores cualquier columna con 'evol'
                    for i in range(6, min(len(df.columns), 15)):
                        col_name = col_names_lower[i]
                        if 'evol' in col_name or 'evolution' in col_name:
                            evo3_idx = i
                            print(f"   Found Evolution 3 (fallback search) at column {i}")
                            break
                    
                    # Si aún no encontramos, intentar usar la misma columna que Component 3
                    if evo3_idx is None:
                        # Buscar Component 3 index usado en la visualización
                        active_viz = processor.viz_auto.get_active_visualization()
                        if hasattr(active_viz, 'parsed_data') and len(active_viz.parsed_data) > 0:
                            # Usar el índice que detectó el sistema para Component 3
                            # Usualmente es la última columna o cerca
                            if len(df.columns) > 10:
                                evo3_idx = len(df.columns) - 1  # Última columna
                                print(f"   Using last column as Evolution 3: {evo3_idx}")
            
            if evo1_idx is None or evo2_idx is None or gen2_idx is None:
                return jsonify({'success': False, 'error': 'Evolution data not available in CSV'})
            
            # Extraer datos de evolución del CSV ORIGINAL
            original_evo1 = []
            original_evo2 = []
            original_evo3 = []
            gen2_values = []
            
            for idx, row in df.iterrows():
                try:
                    evo1 = float(row.iloc[evo1_idx])
                    evo2 = float(row.iloc[evo2_idx])
                    gen2 = float(row.iloc[gen2_idx])
                    
                    if pd.isna(evo1) or pd.isna(evo2) or pd.isna(gen2):
                        continue
                    
                    # Para 3D, también necesitamos Evolution 3 
                    if processor.viz_auto.is_3d():
                        if evo3_idx is not None:
                            evo3 = float(row.iloc[evo3_idx])
                            if pd.isna(evo3):
                                continue
                            original_evo3.append(evo3)
                        else:
                            continue  # Saltar si no hay Evolution 3 en modo 3D
                    
                    original_evo1.append(evo1)
                    original_evo2.append(evo2)
                    gen2_values.append(gen2)
                            
                except (ValueError, TypeError, IndexError) as e:
                    print(f"   Skipping row {idx}: {e}") 
                    continue
            
            if len(original_evo1) == 0:
                return jsonify({'success': False, 'error': 'No valid evolution points found'})
            
            print(f"   ✓ Extracted {len(original_evo1)} evolution points")  # ✅ AGREGAR
            if processor.viz_auto.is_3d():
                print(f"   ✓ 3D mode: Evolution 3 has {len(original_evo3)} points")

            # 🔥 APLICAR REDUCCIÓN A LOS DATOS DE EVOLUCIÓN
            if processor.dim_reducer and processor.dim_reducer.model:
                print(f"   → Applying {processor.reduction_method.upper()} to evolution data...")
                
                # Construir matriz de evolución
                if processor.viz_auto.is_3d() and len(original_evo3) > 0:
                    evo_matrix = np.column_stack([original_evo1, original_evo2, original_evo3])
                else:
                    evo_matrix = np.column_stack([original_evo1, original_evo2])
                
                n_evo_samples = evo_matrix.shape[0]
                print(f"   Evolution samples: {n_evo_samples}")

                # Aplicar el MISMO escalador usado en los datos principales
                #if processor.dim_reducer.scaler:
                #    evo_matrix_scaled = processor.dim_reducer.scaler.transform(evo_matrix)
                #else:
                #    evo_matrix_scaled = evo_matrix

                if processor.dim_reducer.preprocessing_applied:
                    # Crear y ajustar un nuevo scaler específico para evolución
                    evo_scaler = StandardScaler()
                    evo_matrix_scaled = evo_scaler.fit_transform(evo_matrix)
                    print(f"   ✓ Applied NEW StandardScaler for evolution data ({evo_matrix.shape[1]} features)")
                else:
                    evo_matrix_scaled = evo_matrix
                    print(f"   ℹ️ No scaling applied to evolution data")
                
                # Transformar con el modelo ya entrenado
                try:
                    evo_reduced = processor.dim_reducer.model.transform(evo_matrix_scaled)
                except Exception as e:
                    print(f"   ⚠️ Transform failed: {e}")
                    print(f"   Trying to re-fit model with evolution data...")
                    
                    # Si transform falla, re-entrenar el modelo solo para visualización
                    if processor.reduction_method == 'pca':
                        temp_model = PCA(n_components=processor.viz_auto.get_mode() == '3D' and 3 or 2)
                        evo_reduced = temp_model.fit_transform(evo_matrix_scaled)
                    elif processor.reduction_method in ['tsne', 't-sne']:
                        # ✅ t-SNE: NO puede transformar, reusar coordenadas del embedding principal
                        print(f"   → t-SNE detected: using coordinate reuse instead of re-fitting")
                        
                        main_data = processor.dim_reducer.reduced_data
                        evo_reduced = []
                        
                        # Mapear índices de Evolution a coordenadas ya calculadas
                        for i in range(len(original_evo1)):
                            idx = int(original_evo1[i])  # Usar Evolution 1 como índice
                            if 0 <= idx < len(main_data):
                                evo_reduced.append(main_data[idx])
                            else:
                                print(f"   ⚠️ Index {idx} out of range, skipping")
                        
                        evo_reduced = np.array(evo_reduced)
                        print(f"   ✓ Reused t-SNE coordinates for {len(evo_reduced)} evolution points")
                    elif processor.reduction_method == 'umap':
                        # Ajustar n_neighbors para UMAP con datasets pequeños
                        n_components = 3 if processor.viz_auto.get_mode() == '3D' else 2
                        max_neighbors = n_evo_samples - 1
                        optimal_neighbors = min(15, max(5, int(max_neighbors * 0.8)))
                        
                        print(f"   → UMAP for evolution: n_samples={n_evo_samples}, n_neighbors={optimal_neighbors}")
                        
                        temp_model = umap.UMAP(
                            n_components=n_components,
                            n_neighbors=optimal_neighbors,
                            min_dist=0.1,
                            random_state=42
                        )
                        evo_reduced = temp_model.fit_transform(evo_matrix_scaled)
                    else:
                        return jsonify({'success': False, 'error': 'Could not transform evolution data'})

                evolution_data = {
                    'x': evo_reduced[:, 0].tolist(),
                    'y': evo_reduced[:, 1].tolist(),
                    'text': [f"Generation: {int(g)}" for g in gen2_values]
                }
                
                if processor.viz_auto.is_3d() and evo_reduced.shape[1] >= 3:
                    evolution_data['z'] = evo_reduced[:, 2].tolist()
                
                print(f"   ✓ Evolution reduced: {len(evolution_data['x'])} points")
                
            else:
                # No hay reductor, usar datos originales
                evolution_data = {
                    'x': original_evo1,
                    'y': original_evo2,
                    'text': [f"Generation: {int(g)}" for g in gen2_values]
                }
                
                if processor.viz_auto.is_3d() and len(original_evo3) > 0:
                    evolution_data['z'] = original_evo3
        
        else:
            # Sin método de reducción, usar datos del CSV directamente
            print("   ✓ Using original CSV data (no reduction)")
            
            df = processor.df_original
            col_names_lower = [str(col).lower().strip() for col in df.columns]
            
            evo1_idx = None
            evo2_idx = None
            evo3_idx = None
            gen2_idx = None
            
            for i, name in enumerate(col_names_lower):
                if 'evolution 1' in name or 'evolution1' in name or 'evol 1' in name or 'evo1' in name:  # ✅ AGREGAR
                    evo1_idx = i
                elif 'evolution 2' in name or 'evolution2' in name or 'evol 2' in name or 'evo2' in name:  # ✅ AGREGAR
                    evo2_idx = i
                elif 'evolution 3' in name or 'evolution3' in name or 'evol 3' in name or 'evo3' in name:  # ✅ AGREGAR
                    evo3_idx = i
                elif 'generation 2' in name or 'generacion 2' in name or 'gen 2' in name or 'gen2' in name:  # ✅ AGREGAR
                    gen2_idx = i
            
            if evo1_idx is None and len(df.columns) > 3:
                evo1_idx = 3
            if evo2_idx is None and len(df.columns) > 4:
                evo2_idx = 4
            if gen2_idx is None and len(df.columns) > 5:
                gen2_idx = 5

            # Para 3D, buscar Evolution 3 
            if processor.viz_auto.is_3d():
                if evo3_idx is None:
                    # Buscar en posiciones alternativas
                    for i in range(6, min(len(df.columns), 15)):
                        name = col_names_lower[i]
                        if 'evolution' in name or 'evol' in name:
                            evo3_idx = i
                            print(f"   Found Evolution 3 (alternative) at column {i}")
                            break
                    
                    # Segundo fallback: buscar "Componente 3" / "Component 3"
                    if evo3_idx is None:
                        for i in range(6, min(len(df.columns), 15)):
                            name = col_names_lower[i]
                            if 'componente 3' in name or 'component 3' in name or 'comp 3' in name or 'pc3' in name:
                                evo3_idx = i
                                print(f"   Found Evolution 3 via Component 3 name at column {i}")
                                break
                    
                    # Tercer fallback: buscar columnas numéricas EXCLUYENDO metadata
                    if evo3_idx is None:
                        metadata_keywords = ['best', 'train', 'test', 'fitness', 'size', 'tamano', 'tamaño', 'expr', 'expression', 'norm']
                        
                        for i in range(6, min(len(df.columns), 15)):
                            name = col_names_lower[i]
                            
                            # Saltar columnas de metadata
                            if any(kw in name for kw in metadata_keywords):
                                continue
                            
                            try:
                                # Verificar que sea numérica con rango significativo
                                test_col = pd.to_numeric(df.iloc[:, i], errors='coerce')
                                valid_count = test_col.notna().sum()
                                
                                if valid_count > 10:
                                    col_range = test_col.max() - test_col.min()
                                    
                                    # Debe tener variabilidad (no ser binaria como IsBest)
                                    if col_range > 1.0 and test_col.nunique() > 5:
                                        evo3_idx = i
                                        print(f"   Using column {i} as Evolution 3 (numeric fallback): {df.columns[i]}")
                                        print(f"      Range: {col_range:.2f}, Unique values: {test_col.nunique()}")
                                        break
                            except:
                                continue
                    
                    # Último recurso: usar la última columna del CSV
                    if evo3_idx is None and len(df.columns) > 10:
                        evo3_idx = len(df.columns) - 1
                        print(f"   Using last column as Evolution 3 (last resort): {df.columns[evo3_idx]}")
                
                # Si después de todos los intentos no hay Evolution 3, mostrar columnas disponibles
                if evo3_idx is None:
                    print(f"   WARNING: Evolution 3 not found for 3D mode")
                    print(f"   Available columns: {list(df.columns)}")
                    return jsonify({'success': False, 'error': 'Evolution 3 column not found for 3D visualization. Check available columns in console.'})
            
            evolution_data = {'x': [], 'y': [], 'z': [], 'text': []}
            
            for idx, row in df.iterrows():
                try:
                    evo1 = float(row.iloc[evo1_idx])
                    evo2 = float(row.iloc[evo2_idx])
                    gen2 = float(row.iloc[gen2_idx])
                    
                    if pd.isna(evo1) or pd.isna(evo2) or pd.isna(gen2):
                        continue
                    
                    evolution_data['x'].append(evo1)
                    evolution_data['y'].append(evo2)
                    evolution_data['text'].append(f"Generation: {int(gen2)}")
                    
                    if processor.viz_auto.is_3d() and evo3_idx is not None:
                        evo3 = float(row.iloc[evo3_idx])
                        if not pd.isna(evo3):
                            evolution_data['z'].append(evo3)
                        else:
                            evolution_data['x'].pop()
                            evolution_data['y'].pop()
                            evolution_data['text'].pop()
                            
                except (ValueError, TypeError, IndexError):
                    continue
        
        if len(evolution_data['x']) == 0:
            return jsonify({'success': False, 'error': 'No valid evolution points found'})
        
        return jsonify({
            'success': True,
            'evolution_data': evolution_data
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Evolution error: {str(e)}'})
    
@app.route('/api/animation', methods=['GET'])
def get_animation_data():
    """
    Obtiene datos para animación frame por frame
    Retorna configuración de frames para Plotly
    """
    try:
        result = processor.get_animated_figure_data()
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Animation error: {str(e)}'})


@app.route('/api/change_method', methods=['POST'])
def change_reduction_method():
    """
    IMPROVED VERSION with better error handling
    """
    print("\n" + "="*80)
    print("🔧 CHANGE_METHOD ENDPOINT CALLED")
    print("="*80)
    
    try:
        # 1. Verify data loaded
        if not processor.is_loaded:
            print("❌ ERROR: No data loaded")
            return jsonify({
                'success': False, 
                'error': 'No data loaded. Please upload a CSV file first.'
            }), 400
        
        print("✅ Processor has data loaded")
        
        # 2. Parse JSON
        try:
            data = request.get_json()
            if not data:
                return jsonify({'success': False, 'error': 'Empty request body'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': f'Invalid JSON: {str(e)}'}), 400
        
        # 3. Extract parameters
        method = str(data.get('method', 'pca')).lower().strip()
        n_components = int(data.get('n_components', 3))
        colormap = data.get('colormap', None)
        
        print(f"📋 Parameters: method={method}, n_components={n_components}")
        
        # 4. Validate method
        valid_methods = ['none', 'pca', 'tsne', 't-sne', 'umap', 'kernelpca']
        if method not in valid_methods:
            return jsonify({
                'success': False,
                'error': f"Invalid method: '{method}'. Valid: {', '.join(valid_methods)}"
            }), 400
        
        # 5. Determine n_components from current mode
        try:
            current_mode = processor.viz_auto.get_mode()
            n_components = 3 if current_mode == '3D' else 2
            print(f"✅ Mode: {current_mode}, n_components: {n_components}")
        except Exception as e:
            print(f"⚠️ Could not determine mode: {e}")
        
        # 6. Apply colormap if provided
        if colormap:
            try:
                processor.change_color_map(colormap)
                print(f"🎨 Colormap applied: {colormap}")
            except Exception as e:
                print(f"⚠️ Colormap warning: {e}")
        
        # 7. Apply reduction method with timeout protection
        print(f"\n🔄 Applying {method.upper()}...")
        
        try:
            if method == 'none':
                result = {
                    'success': True,
                    'method': 'none',
                    'message': 'Using original CSV data'
                }
            else:
                # 🔧 FIX: Add timeout monitoring
                import time
                start_time = time.time()
                
                result = processor.apply_dimensionality_reduction(
                    method=method,
                    n_components=n_components
                )
                
                elapsed = time.time() - start_time
                print(f"  ⏱️ Completed in {elapsed:.2f}s")
                
                if not result.get('success'):
                    error_msg = result.get('error', 'Unknown error')
                    print(f"  ❌ Reduction failed: {error_msg}")
                    return jsonify(result), 500
        
        except TimeoutError as e:
            print(f"  ❌ TIMEOUT: {e}")
            return jsonify({
                'success': False,
                'error': 'Method timed out. Try a faster method (PCA) or reduce dataset size.'
            }), 504
            
        except MemoryError as e:
            print(f"  ❌ MEMORY ERROR: {e}")
            return jsonify({
                'success': False,
                'error': 'Insufficient memory. Try PCA or reduce dataset size.'
            }), 507
            
        except Exception as e:
            print(f"  ❌ EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': f'Error applying reduction: {str(e)}'
            }), 500
        
        # 8. Generate visualization data
        print("\n📊 Generating visualization...")
        
        try:
            viz_data = processor.get_visualization_data()
            
            if not viz_data.get('success'):
                error_msg = viz_data.get('error', 'Unknown error')
                print(f"❌ Visualization failed: {error_msg}")
                return jsonify({
                    'success': False,
                    'error': f"Visualization failed: {error_msg}"
                }), 500
            
            print(f"✅ Visualization OK (mode={viz_data.get('mode')})")
            
        except Exception as e:
            print(f"❌ Visualization exception: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': f'Error generating visualization: {str(e)}'
            }), 500
        
        # 9. Build response
        result['visualization'] = viz_data
        result['should_reload_evolution'] = True
        
        print("\n" + "="*80)
        print("✅ SUCCESS: Method changed successfully")
        print("="*80 + "\n")
        
        return jsonify(result), 200
    
    except Exception as e:
        print("\n" + "="*80)
        print("💥 CRITICAL ERROR:")
        print("="*80)
        import traceback
        traceback.print_exc()
        print("="*80 + "\n")
        
        return jsonify({
            'success': False, 
            'error': f'Server error: {str(e)}',
            'error_type': type(e).__name__
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify server is responsive
    """
    try:
        status = {
            'success': True,
            'server': 'running',
            'data_loaded': processor.is_loaded,
            'reduction_method': processor.reduction_method,
            'timestamp': time.time()
        }
        
        if processor.is_loaded:
            active_viz = processor.viz_auto.get_active_visualization()
            if active_viz:
                status['points'] = len(active_viz.values)
                status['mode'] = processor.viz_auto.get_mode()
        
        return jsonify(status), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/config/colormap', methods=['POST'])
def change_colormap():
    """
    Cambia el mapa de colores
    Body: { "colormap": "spectrum|viridis|plasma|magma|cividis|blue-red|purple-pink" }
    """
    try:
        data = request.get_json()
        colormap = data.get('colormap', 'spectrum')
        
        result = processor.change_color_map(colormap)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Colormap error: {str(e)}'})


@app.route('/api/config/scale', methods=['POST'])
def change_scale():
    """
    Cambia la escala de visualización
    Body: { "scale": "default|training|validation|size" }
    """
    try:
        data = request.get_json()
        scale = data.get('scale', 'default')
        
        result = processor.change_scale(scale)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Scale error: {str(e)}'})


@app.route('/api/info', methods=['GET'])
def get_info():
    """
    Obtiene información general del estado actual
    """
    try:
        if not processor.is_loaded:
            return jsonify({
                'success': True,
                'loaded': False,
                'message': 'No data loaded'
            })
        
        active_viz = processor.viz_auto.get_active_visualization()
        
        info = {
            'success': True,
            'loaded': True,
            'mode': processor.viz_auto.get_mode(),
            'total_generations': active_viz.how_many_generations if active_viz else 0,
            'total_individuals': len(active_viz.IDs) if active_viz else 0,
            'reduction_method': processor.reduction_method,
            'has_convergence': processor.viz_auto.can_show_convergence() if active_viz else False
        }
        
        return jsonify(info)
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'Info error: {str(e)}'})


# ========== MANEJO DE ERRORES ==========

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


# ========== EJECUCIÓN ==========
if __name__ == '__main__':
    print("\n" + "="*60)
    print("  GSGP Visualization Server")
    print("  Enhanced with 2D/3D automatic detection")
    print("  Methods: PCA, t-SNE, UMAP, KernelPCA")
    print("="*60 + "\n")
    
    # Custom request handler with longer timeout
    class CustomRequestHandler(WSGIRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 120  
        
    app.run(
        debug=True, 
        host='0.0.0.0', 
        port=5000,
        threaded=True,
        request_handler=CustomRequestHandler  # Use custom handler
    )