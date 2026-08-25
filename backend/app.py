#app.py
"""
Enhanced Flask Application para GSGP Visualization
Integra procesamiento mejorado con visualización 2D/3D automática
"""

# Cargar variables de entorno desde .env
import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))


from processor import processor
from flask import Flask, jsonify, render_template, request, send_file
import io
import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler
import umap
from interpretation import run_full_interpretation
import traceback
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import json
from io import BytesIO
from interpretation import get_interpretation_history as get_history
from gif_generator import generate_scatter_gif
from gif_generator import generate_convergence_gif

# Definir rutas absolutas
template_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'static', 'templates')
static_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)

# Configuración para operaciones largas (UMAP, t-SNE)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['TIMEOUT'] = 300  # 5 minutos timeout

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
    Detecta automáticamente modo 2D/3D y RESPETA columnas activas del usuario
    """
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'error': 'Please upload a CSV file'})
        
        # ✅ NUEVO: Leer configuración de columnas del frontend
        cols_active_json = request.form.get('colsActive', None)
        cols_active = None
        
        if cols_active_json:
            try:
                cols_active = json.loads(cols_active_json)
                print(f"\n{'='*60}")
                print(f"📋 USER COLUMN CONFIGURATION RECEIVED")
                print(f"{'='*60}")
                print(f"   Raw colsActive: {cols_active}")
                
                # Validar formato del array
                if not isinstance(cols_active, list) or len(cols_active) != 8:
                    print(f"   ⚠️ Invalid format (expected list of 8 values), ignoring")
                    cols_active = None
                else:
                    active_count = sum(1 for val in cols_active if val != 0)
                    disabled_count = sum(1 for val in cols_active if val == 0)
                    
                    print(f"   ✅ Valid format detected")
                    print(f"   Active columns: {active_count}")
                    print(f"   Disabled columns: {disabled_count}")
                    
                    # Mostrar detalle
                    column_names = ['IsBest', 'Training', 'Train_Norm', 'Testing', 'Test_Norm', 'Size', 'Size_Norm', 'Expression']
                    for i, (name, val) in enumerate(zip(column_names, cols_active)):
                        status = f"✅ ACTIVE (col {val})" if val != 0 else "❌ DISABLED"
                        print(f"   [{i}] {name}: {status}")
                    
                    print(f"{'='*60}\n")
                    
            except json.JSONDecodeError as e:
                print(f"⚠️ Error parsing colsActive JSON: {e}")
                cols_active = None
        else:
            print("\nℹ️ No colsActive provided, will auto-detect all columns")
        
        # Leer contenido del archivo
        file_content = file.read().decode('utf-8')
        
        # Pasar cols_active al procesador (puede ser None para auto-detección)
        result = processor.load_csv_data(file_content, cols_active=cols_active)
        
        return jsonify(result)
    
    except Exception as e:
        traceback.print_exc()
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
    Formato: { generation: [...], best_fitness_train: [...], mean_fitness_train: [...] }
    """
    try:
        if not processor.is_loaded:
            return jsonify({
                'success': False, 
                'error': 'No data loaded. Please upload a CSV file first.'
            })
        
        result = processor.get_convergence_data()
        
        if not result:
            return jsonify({
                'success': False,
                'error': 'No convergence data available. Check that your CSV has IsBest and Training columns.'
            })
        
        # 🔥 VERIFICAR que result tenga la estructura correcta
        if not result.get('success', False):
            return jsonify({
                'success': False,
                'error': result.get('error', 'Unknown error retrieving convergence data')
            })
        
        return jsonify(result)
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            'success': False, 
            'error': f'Convergence error: {str(e)}'
        })

@app.route('/api/evolution', methods=['GET'])
def get_evolution():
    """
    Obtiene datos para el trace de evolucion de la mejor solucion.
    CORREGIDO: Extrae los individuos con IsBest=1 directamente de los datos
    de visualizacion activos, garantizando perfecta sincronizacion con el
    scatter plot (mismo espacio de coordenadas).
    """
    try:
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded'})

        active_viz = processor.viz_auto.get_active_visualization()

        if not active_viz:
            return jsonify({'success': False, 'error': 'No active visualization'})

        is_3d = processor.viz_auto.is_3d()

        # Extraer el mejor individuo por generacion directamente de la visualizacion.
        # Usa los mismos datos que plotAllGenerations() en el frontend,
        # por lo que las coordenadas siempre coincidiran con los puntos en pantalla.
        best_by_gen = {}
        n = len(active_viz.values)
        values3 = getattr(active_viz, 'values3', [])

        for i in range(n):
            is_best = active_viz.is_best_values[i]
            gen = active_viz.generations[i]

            if gen is None:
                continue
            try:
                gen_num = float(gen)
            except (ValueError, TypeError):
                continue

            if np.isnan(gen_num) or gen_num <= 0:
                continue

            # Solo individuos marcados como IsBest
            if is_best not in (1, True, 1.0):
                continue

            x = active_viz.values[i]
            y = active_viz.values2[i]

            if x is None or y is None:
                continue
            try:
                if np.isnan(float(x)) or np.isnan(float(y)):
                    continue
            except (TypeError, ValueError):
                continue

            # Un mejor individuo por generacion (primer IsBest encontrado)
            if gen_num not in best_by_gen:
                point = {'x': float(x), 'y': float(y), 'gen': gen_num}
                if is_3d and i < len(values3):
                    z = values3[i]
                    try:
                        z_f = float(z)
                        if not np.isnan(z_f):
                            point['z'] = z_f
                    except (TypeError, ValueError):
                        pass
                best_by_gen[gen_num] = point

        if not best_by_gen:
            # Fallback: IsBest column not configured.
            # Pick the first valid individual per generation so the trace still renders.
            print("   ⚠️ No IsBest found — using first individual per generation as fallback")
            for i in range(n):
                gen = active_viz.generations[i]
                if gen is None:
                    continue
                try:
                    gen_num = float(gen)
                except (ValueError, TypeError):
                    continue
                if np.isnan(gen_num) or gen_num <= 0:
                    continue
                x = active_viz.values[i]
                y = active_viz.values2[i]
                if x is None or y is None:
                    continue
                try:
                    if np.isnan(float(x)) or np.isnan(float(y)):
                        continue
                except (TypeError, ValueError):
                    continue
                if gen_num not in best_by_gen:
                    point = {'x': float(x), 'y': float(y), 'gen': gen_num}
                    if is_3d and i < len(values3):
                        z = values3[i]
                        try:
                            z_f = float(z)
                            if not np.isnan(z_f):
                                point['z'] = z_f
                        except (TypeError, ValueError):
                            pass
                    best_by_gen[gen_num] = point

            if not best_by_gen:
                return jsonify({
                    'success': False,
                    'error': 'No data found for evolution trace. Please upload your CSV first.'
                })

        sorted_gens = sorted(best_by_gen.keys())

        evolution_data = {
            'x': [best_by_gen[g]['x'] for g in sorted_gens],
            'y': [best_by_gen[g]['y'] for g in sorted_gens],
            'text': [f"Generation: {int(g)}" for g in sorted_gens]
        }

        if is_3d:
            z_vals = [best_by_gen[g].get('z', 0) for g in sorted_gens]
            evolution_data['z'] = z_vals

        print(f"   ✓ Evolution trace built from IsBest: {len(evolution_data['x'])} generations")

        return jsonify({
            'success': True,
            'evolution_data': evolution_data
        })

    except Exception as e:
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
    Cambia el método de reducción de dimensionalidad sin recargar archivo
    Body: { "method": "pca|tsne|umap|none", "n_components": 2|3 }
    """
    try:
        data = request.get_json()
        method = data.get('method', 'pca')
        n_components = data.get('n_components', 3)
        colormap = data.get('colormap', None)

        # Determinar n_components según modo actual
        current_mode = processor.viz_auto.get_mode()
        if current_mode == '3D':
            n_components = 3
        else:
            n_components = 2

        # Aplicar colormap si se proporcionó
        if colormap:
            processor.change_color_map(colormap)
        
        # Aplicar nuevo método
        result = processor.apply_dimensionality_reduction(
            method=method,
            n_components=n_components
        )
        
        #Siempre retornar datos de visualización actualizados
        if result['success']:
            viz_data = processor.get_visualization_data()
            if viz_data['success']:
                result['visualization'] = viz_data
            
            #Limpiar evolution trace si existe
            result['should_reload_evolution'] = True
        
        return jsonify(result)
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Method change error: {str(e)}'})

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


# ========== INTERPRETACIÓN CON IA ==========

@app.route('/api/interpret', methods=['POST'])
def interpret_data():
    """
    Ejecuta el pipeline completo de interpretación con IA:
    1. Recolecta métricas
    2. Genera imagen de convergencia
    3. Llama a Gemini
    4. Genera PDF
    5. Retorna el PDF como descarga
    """
    try:
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded. Please upload a CSV first.'})
        
        # Metadata opcional del frontend
        data = request.get_json(silent=True) or {}
        lang = data.get('lang', data.get('language', 'en'))
        metadata = {
            'run_id': data.get('run_id', f"gsgp_run"),
            'algorithm': data.get('algorithm', 'GSGP'),
            'dataset': data.get('dataset', 'Unknown'),
        }
        
        # Ejecutar pipeline
        result = run_full_interpretation(processor, metadata, lang=lang)
        
        if not result.get('success'):
            return jsonify(result)
        
        # Retornar PDF como archivo descargable
        pdf_buffer = BytesIO(result['pdf_bytes'])
        pdf_buffer.seek(0)
        
        filename = f"GSGP_Report_{result['run_id']}.pdf"
        
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Interpretation error: {str(e)}'})


@app.route('/api/interpret/history', methods=['GET'])
def get_interpretation_history():
    """Retorna historial de interpretaciones guardadas"""
    try:
        history = get_history()
        return jsonify({'success': True, 'history': history})
    except Exception as e:
        return jsonify({'success': False, 'error': f'History error: {str(e)}'})


# ========== GENERACIÓN DE GIF EN SERVIDOR ==========

@app.route('/api/gif/scatter', methods=['GET'])
def generate_scatter_gif_endpoint():
    """
    Genera GIF animado del scatter plot en el servidor.
    Query params:
      - rotation=true : GIF de rotación 3D (360°)
      - (sin rotation) : GIF de generaciones incrementales
    """
    try:
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded. Please upload a CSV first.'})
        
        rotation = request.args.get('rotation', 'false').lower() == 'true'
        show_evolution = request.args.get('evolution', 'false').lower() == 'true'
        force_mode = request.args.get('mode', None)  # '2D' or '3D' override from frontend
        use_gen_as_z = request.args.get('gen_as_z', 'false').lower() == 'true'
        lang = request.args.get('lang', 'en')
        
        gif_bytes = generate_scatter_gif(processor, rotation=rotation, show_evolution=show_evolution, force_mode=force_mode, use_gen_as_z=use_gen_as_z, lang=lang)
        if not gif_bytes:
            return jsonify({'success': False, 'error': 'No data available to generate GIF'})
        
        gif_buffer = io.BytesIO(gif_bytes)
        gif_buffer.seek(0)
        
        gif_type = 'rotation' if rotation else 'generations'
        mode = processor.viz_auto.get_mode()
        filename = f"gsgp_scatter_{mode}_{gif_type}.gif"
        
        return send_file(
            gif_buffer,
            mimetype='image/gif',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'GIF generation error: {str(e)}'})


@app.route('/api/gif/convergence', methods=['GET'])
def generate_convergence_gif_endpoint():
    """
    Genera GIF animado de la gráfica de convergencia en el servidor.
    Las trazas aparecen progresivamente.
    """
    try:
        if not processor.is_loaded:
            return jsonify({'success': False, 'error': 'No data loaded. Please upload a CSV first.'})
        
        gif_bytes = generate_convergence_gif(processor)
        
        if not gif_bytes:
            return jsonify({'success': False, 'error': 'No convergence data available'})
        
        gif_buffer = io.BytesIO(gif_bytes)
        gif_buffer.seek(0)
        
        filename = f"gsgp_convergence.gif"
        
        return send_file(
            gif_buffer,
            mimetype='image/gif',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Convergence GIF error: {str(e)}'})


# ========== MANEJO DE ERRORES ==========

@app.route('/download-sample/<int:dataset_id>')
def download_sample(dataset_id):
    """Descarga uno de los datasets de muestra (2 = 2D, 3 = 3D)"""
    samples = {
        2: ('output_file2.csv', 'sample_2d.csv'),
        3: ('output_file3.csv', 'sample_3d.csv'),
    }
    if dataset_id not in samples:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404

    filename, download_name = samples[dataset_id]
    root_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    filepath = os.path.abspath(os.path.join(root_dir, filename))

    if not os.path.exists(filepath):
        print(f"[download-sample] File not found: {filepath}")
        return jsonify({'success': False, 'error': 'File not found on server', 'path_checked': filepath}), 404

    return send_file(filepath, as_attachment=True, download_name=download_name)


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
    print("  Methods: PCA, t-SNE, UMAP")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)