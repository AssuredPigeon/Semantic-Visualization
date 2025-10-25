#visualization_3d.py
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from typing import List, Tuple, Dict, Optional, Set
from dataclasses import dataclass

@dataclass
class Visualization3DConfig:
    """Configuracion especifica para visualizacion 3D"""
    camera_distance: float = 1000
    rotation_speed: float = 1.0
    point_size: int = 5
    auto_rotate: bool = False
    current_color_map: str = 'spectrum'
    table_selection_mode: bool = False
    hover_enabled: bool = True
    hide_symbolic: bool = False
    show_convergence: bool = False
    scale_mode: str = 'default'
    # Configuración de evolución
    evolution_marker_size: int = 5  # Tamaño de las X de evolución
    evolution_opacity: float = 0.7   # Opacidad de las X

class Visualization3D:
    """
    Clase para manejar la visualizacion 3D de GSGP Semantic Space
    Traduccion completa del codigo JavaScript visualization-3d.js a Python
    """
    
    def __init__(self):
        # Datos principales (estructura similar a Visualization2D)
        self.parsed_data = []
        self.values = []  # Componente 1
        self.values2 = []  # Componente 2
        self.values3 = []  # Componente 3 (nuevo para 3D)
        self.generations = []
        self.generations2 = []  # Para evolucion
        self.IDs = []
        self.is_best_values = []
        self.train_values = []
        self.train_normalized_values = []
        self.test_values = []
        self.test_normalized_values = []
        self.size_values = []
        self.size_normalized_values = []
        self.expressions = []
        
        # Variables de control
        self.how_many_generations = 0
        self.first_positive = None
        self.second_positive = None
        self.plot_initialized = False
        self.plot_initialized_convergence = False
        self.upload_file = False
        
        # Colores y visualizacion
        self.colors = []
        self.default_sizes = []
        self.guarda_default_sizes = []
        
        # Configuracion 3D
        self.config = Visualization3DConfig()
        
        # Seleccion y filtros
        self.selected_rows: Set[str] = set()
        self.removed_rows: List[str] = []
        self.manual_selected_generations: Set[int] = set()
        self.removed_generations: Set[int] = set()
        
        # Control de animacion
        self.animation_state = {'playing': False, 'paused': False, 'current_index': 0}
        
        # Trace y elementos graficos
        self.trace_evolution = None
        self.last_values_loaded = False
        
        # Control de funciones
        self.show_all_active = False
        self.cambio_escala = False
        
        # Columnas activas por defecto
        self.cols_active = [0, 0, 0, 0, 0, 0, 0, 0]
        
        # Datos desplegados actualmente
        self.deployed_indices = []
        
        # Rotacion de camara
        self.rotation = {'x': 0, 'y': 0}
    
    def process_csv_data(self, csv_data: pd.DataFrame, cols_active: List[int]) -> bool:
        """
        Procesa los datos del CSV cargado para visualizacion 3D
        
        Args:
            csv_data: DataFrame con los datos del CSV
            cols_active: Lista de columnas activas [isBest, train, trainNorm, test, testNorm, size, sizeNorm, expression]
            
        Returns:
            bool: True si el procesamiento fue exitoso
        """
        try:
            self.cols_active = cols_active
            
            # Resetear datos previos
            self._reset_data()
            
            # Validar columnas
            num_columns = len(csv_data.columns)
            if not self._validate_cols_active(cols_active, num_columns):
                return False
            
            # ========== BUSCAR EL COMPONENTE 3 EN CUALQUIER POSICION ==========
            comp3_index = self._find_component3_index(csv_data)

            print(f"\n----- COMPONENT 3 DEBUG: ------")
            print(f"   Selected column index: {comp3_index}")
            print(f"   Column name: {csv_data.columns[comp3_index]}")
            print(f"   Sample values: {csv_data.iloc[:5, comp3_index].tolist()}")
            print(f"   Min value: {csv_data.iloc[:, comp3_index].min()}")
            print(f"   Max value: {csv_data.iloc[:, comp3_index].max()}")
            print(f"   Mean value: {csv_data.iloc[:, comp3_index].mean()}\n")
            
            # Procesar cada fila del CSV
            id_counter = 0
            for idx, row in csv_data.iterrows():
                # Extraer valores basicos (componentes 1, 2, 3 y generacion)
                comp1 = float(row.iloc[0])
                comp2 = float(row.iloc[1])
                generation = float(row.iloc[2])
                
                if comp3_index < len(row):
                    val = row.iloc[comp3_index]
                    comp3 = float(val) if pd.notna(val) else np.nan
                else:
                    comp3 = np.nan

                # Y luego filtrar filas con NaN en CUALQUIER componente
                if np.isnan(comp1) or np.isnan(comp2) or np.isnan(comp3):
                    continue  # Saltar fila completa
                data_values = [comp1, comp2, comp3]
                
                # Extraer valores adicionales para evolucion siestan disponibles
                data_values2 = []
                generation2 = np.nan
                if len(row) > 5:
                    try:
                        data_values2 = [float(row.iloc[4]), float(row.iloc[3]), float(row.iloc[comp3_index])]
                        generation2 = float(row.iloc[5])
                    except:
                        data_values2 = [np.nan, np.nan, np.nan]
                        generation2 = np.nan
                
                # Extraer columnas opcionales segun cols_active
                is_best = self._safe_extract_int(row, cols_active[0])
                train = self._safe_extract_float(row, cols_active[1])
                train_norm = self._safe_extract_float(row, cols_active[2])
                test = self._safe_extract_float(row, cols_active[3])
                test_norm = self._safe_extract_float(row, cols_active[4])
                size = self._safe_extract_int(row, cols_active[5])
                size_norm = self._safe_extract_float(row, cols_active[6])
                expression = self._safe_extract_str(row, cols_active[7])
                
                # Almacenar datos procesados
                self.parsed_data.append([
                    data_values, data_values2, generation, generation2, 
                    is_best, train, train_norm, test, test_norm, 
                    size, size_norm, expression
                ])
                
                self.values.append(comp1)
                self.values2.append(comp2)
                self.values3.append(comp3)
                self.generations.append(generation)
                self.generations2.append(generation2)
                self.IDs.append(id_counter)
                self.is_best_values.append(is_best)
                self.train_values.append(train)
                self.train_normalized_values.append(train_norm)
                self.test_values.append(test)
                self.test_normalized_values.append(test_norm)
                self.size_values.append(size)
                self.size_normalized_values.append(size_norm)
                self.expressions.append(expression)
                
                id_counter += 1
            
            # Post-procesamiento
            self._calculate_generation_info()
            self._initialize_sizes()
            self._fill_missing_normalized_values()
            self.colors = self.generate_colors(self.generations)
            self.plot_initialized = True
            self.upload_file = True
            
            return True
            
        except Exception as e:
            print(f"Error procesando CSV 3D: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _safe_extract_int(self, row, col_idx: int) -> Optional[int]:
        """Extrae un valor entero de forma segura"""
        if col_idx > 0 and len(row) > col_idx:
            try:
                val = row.iloc[col_idx]
                if pd.notna(val):
                    return int(val)
            except:
                pass
        return None
    
    def _find_component3_index(self, csv_data: pd.DataFrame) -> int:
        """
        Encuentra el indice de la columna del Componente 3 en el CSV
        Busca en cualquier posicion despues de las primeras 3 columnas
        
        Returns:
            Indice de la columna del Componente 3, o ultima columna por defecto
        """
        col_names = [str(col).lower().strip() for col in csv_data.columns]
        
        # Estrategia 1: Buscar por nombre
        comp3_keywords = ['componente 3', 'component 3', 'comp 3', 'comp3', 'component3', 'componente3']
        
        for i, name in enumerate(col_names):
            if any(keyword in name for keyword in comp3_keywords):
                print(f"   -> Componente 3 encontrado en columna {i} ({csv_data.columns[i]})")
                return i
        
        # Estrategia 2: Buscar columna numerica que NO sea metadata
        non_component_keywords = [
            'generation', 'gen', 'etiqueta', 'label', 'class',
            'best', 'gbest', 'isbest',
            'train', 'test', 'validation', 'fitness',
            'size', 'tamano', 'tamano',
            'expression', 'expresion', 'symbolic', 'simbolic', 'tree', 'formula',
            'evolution', 'evol', 'normalized', 'norm'
        ]
        
        for i in range(3, len(csv_data.columns)):
            col_name = col_names[i]
            
            # Si el nombre contiene keywords de metadata, saltar
            if any(keyword in col_name for keyword in non_component_keywords):
                continue
            
            # Verificar si la columna tiene valores numericos continuos
            col_vals = csv_data.iloc[:min(30, len(csv_data)), i].dropna()
            
            if len(col_vals) > 5:
                try:
                    col_numeric = pd.to_numeric(col_vals, errors='coerce')
                    numeric_ratio = col_numeric.notna().sum() / len(col_vals)
                    
                    if numeric_ratio > 0.9:
                        unique_vals = col_numeric.nunique()
                        
                        # Si tiene muchos valores unicos (no es generacion)
                        if unique_vals > len(col_vals) * 0.5:
                            val_range = col_numeric.max() - col_numeric.min()
                            
                            if val_range > 5:  # Rango significativo
                                print(f"   -> Componente 3 detectado en columna {i} ({csv_data.columns[i]})")
                                return i
                except:
                    continue
        
        # Por defecto: buscar columna con mayor varianza (excluyendo metadata)
        print("   -> No component found by name, analyzing variance...")
        best_idx = None
        best_variance = 0
        metadata_keywords = ['train', 'test', 'fitness', 'size', 'best', 'expression', 'expr', 'generation', 'gen']

        for i in range(3, len(csv_data.columns)):
            col_name_lower = str(csv_data.columns[i]).lower()
            
            # Saltar columnas de metadata
            if any(kw in col_name_lower for kw in metadata_keywords):
                continue
            
            # Calcular varianza
            try:
                col_vals = pd.to_numeric(csv_data.iloc[:, i], errors='coerce').dropna()
                if len(col_vals) > 10:
                    variance = col_vals.var()
                    value_range = col_vals.max() - col_vals.min()
                    
                    # La columna debe tener varianza significativa
                    if variance > best_variance and value_range > 1.0:
                        best_variance = variance
                        best_idx = i
            except:
                continue

        if best_idx is not None:
            print(f"   -> Using column with highest variance as Component 3: {best_idx} ({csv_data.columns[best_idx]})")
            print(f"      Variance: {best_variance:.2f}")
            return best_idx
        else:
            # Último recurso: última columna
            default_idx = len(csv_data.columns) - 1
            print(f"   -> Using last column as Component 3: {default_idx} ({csv_data.columns[default_idx]})")
            return default_idx
    
    def _safe_extract_float(self, row, col_idx: int) -> Optional[float]:
        """Extrae un valor float de forma segura"""
        if col_idx > 0 and len(row) > col_idx:
            try:
                val = row.iloc[col_idx]
                if pd.notna(val):
                    return float(val)
            except:
                pass
        return None
    
    def _safe_extract_str(self, row, col_idx: int) -> Optional[str]:
        """Extrae un string de forma segura"""
        if col_idx > 0 and len(row) > col_idx:
            try:
                val = row.iloc[col_idx]
                if pd.notna(val) and str(val).strip():
                    return str(val)
            except:
                pass
        return None
    
    def _validate_cols_active(self, cols_active: List[int], num_columns: int) -> bool:
        """Valida que las columnas activas esten dentro del rango"""
        for i, col in enumerate(cols_active):
            if col != 0 and col >= num_columns:
                print(f"Advertencia: Columna {col} fuera de rango (max: {num_columns-1})")
                cols_active[i] = 0
        return True
    
    def _reset_data(self):
        """Resetea solo los datos, manteniendo configuracion"""
        self.parsed_data = []
        self.values = []
        self.values2 = []
        self.values3 = []
        self.generations = []
        self.generations2 = []
        self.IDs = []
        self.is_best_values = []
        self.train_values = []
        self.train_normalized_values = []
        self.test_values = []
        self.test_normalized_values = []
        self.size_values = []
        self.size_normalized_values = []
        self.expressions = []
        self.animation_state['current_index'] = 0
        self.plot_initialized = False
        self.selected_rows.clear()
        self.removed_rows.clear()
        self.manual_selected_generations.clear()
        self.removed_generations.clear()
    
    def _calculate_generation_info(self):
        """Calcula informacion sobre las generaciones"""
        valid_generations = [g for g in self.generations if isinstance(g, (int, float)) and not np.isnan(g) and g > 0]
        if valid_generations:
            self.how_many_generations = int(max(valid_generations))
        
        self._find_first_second_positive()
    
    def _find_first_second_positive(self):
        """Encuentra la primera y segunda generacion positiva diferente"""
        self.first_positive = None
        self.second_positive = None
        
        for gen in self.generations:
            if gen > 0:
                if self.first_positive is None:
                    self.first_positive = gen
                elif gen != self.first_positive:
                    self.second_positive = gen
                    break
    
    def _initialize_sizes(self):
        """Inicializa los tamanos por defecto"""
        self.default_sizes = [self.config.point_size] * (len(self.parsed_data) + 3)
        self.guarda_default_sizes = self.default_sizes.copy()
    
    def _fill_missing_normalized_values(self):
        """Rellena valores faltantes en arrays normalizados con el promedio"""
        def fill_array(arr):
            valid_values = [v for i, v in enumerate(arr) if v is not None and not np.isnan(v) and self.generations[i] > 0]
            if not valid_values:
                return
            
            avg = (min(valid_values) + max(valid_values)) / 2
            
            for i in range(len(arr)):
                if self.generations[i] < 0:
                    if arr[i] is None or np.isnan(arr[i]):
                        arr[i] = avg
        
        if self._is_array_complete(self.train_normalized_values):
            fill_array(self.train_normalized_values)
        
        if self._is_array_complete(self.test_normalized_values):
            fill_array(self.test_normalized_values)
        
        if self._is_array_complete(self.size_normalized_values):
            fill_array(self.size_normalized_values)
    
    def _is_array_complete(self, arr: List) -> bool:
        """Verifica si un array tiene todos los valores completos para generaciones positivas"""
        for i, gen in enumerate(self.generations):
            if isinstance(gen, (int, float)) and gen > 0:
                if i >= len(arr) or arr[i] is None or np.isnan(arr[i]):
                    return False
        return True
    
    def generate_colors(self, generations: List[float]) -> List[str]:
        """Genera colores para cada generacion segun el mapa de colores actual"""
        color_maps = {
            'viridis': ["#440154", "#482878", "#3E4A89", "#31688E", "#26828E", 
                       "#1F9E89", "#35B779", "#6DCD59", "#B4DE2C", "#FDE725"],
            'plasma': ["#0D0887", "#4B03A1", "#7D03A8", "#A522A7", "#CB4679", 
                      "#E06451", "#F1843D", "#FCA636", "#F6D746", "#F0F921"],
            'magma': ["#000004", "#1B0C41", "#4A0C6B", "#781C6D", "#A52C60", 
                     "#CF4446", "#ED6925", "#FB9902", "#F9D225", "#FCFFA4"],
            'cividis': ["#00224E", "#173B6E", "#32528E", "#4F699D", "#6C809E", 
                       "#89979D", "#A5AE9A", "#C0C592", "#DAD987", "#FDEE80"],
            'blue-red': ["#0033CC", "#0066FF", "#3399FF", "#66B2FF", "#99CCFF", 
                        "#FFB85C", "#FF9F28", "#FF7518", "#FF4D00", "#FF1A1A", "#D60000"],
            'purple-pink': ["#E0BBFF", "#D49EFF", "#C183F0", "#A367D6", "#9A4FBF", 
                           "#D78CBB", "#E09FB9", "#F2A8D7", "#F6A3D0", "#FF8ACB", "#FF1F9E"]
        }
        
        colors = []
        
        if not generations:
            return colors
        
        max_generation = self.how_many_generations if self.how_many_generations > 0 else 1
        step = self.second_positive - self.first_positive if self.second_positive and self.first_positive else 1
        if step <= 0:
            step = 1
        total_blocks = max(1, int(max_generation / step))
        
        for generation in generations:
            if generation == -1:
                color = "green"
            elif generation == -2:
                color = "navy"
            elif generation == -3:
                color = "purple"
            elif generation == -5:
                if self.config.current_color_map in ['purple-pink', 'magma']:
                    color = "blue"
                elif self.config.current_color_map == 'blue-red':
                    color = "lime"
                else:
                    color = "red"
            else:
                if self.config.current_color_map == 'spectrum':
                    hue_start = 55
                    hue_end = 270
                    hue_range = hue_end - hue_start
                    
                    block_index = int(generation / step)
                    progress = block_index / total_blocks if total_blocks > 0 else 0
                    hue = (hue_start + progress * hue_range) % 360
                    
                    position_in_block = (generation % step) / step if step > 0 else 0
                    min_lightness = 50
                    max_lightness = 80
                    lightness = min_lightness + position_in_block * (max_lightness - min_lightness)
                    
                    color = f"hsl({hue}, 100%, {lightness}%)"
                else:
                    color_array = color_maps.get(self.config.current_color_map, color_maps['viridis'])
                    block_index = int(generation / step)
                    color_index = round((block_index / total_blocks) * (len(color_array) - 1)) if total_blocks > 0 else 0
                    color_index = min(color_index, len(color_array) - 1)
                    color = color_array[color_index]
            
            colors.append(color)
        
        return colors
    
    def update_color_map(self, new_color_map: str):
        """Actualiza el mapa de colores y regenera los colores"""
        self.config.current_color_map = new_color_map
        self.colors = self.generate_colors(self.generations)
    
    def get_symbol_for_generation(self, generation: float) -> str:
        """
        Retorna el simbolo correspondiente a una generacion
        
        Nota: Scatter3d solo soporta estos simbolos:
        'circle', 'circle-open', 'cross', 'diamond', 'diamond-open', 
        'square', 'square-open', 'x'
        """
        if generation == -1:
            return 'x'
        elif generation == -2:
            return 'diamond'
        elif generation == -3:
            return 'square'
        elif generation == -5:
            return 'diamond-open'
        else:
            return 'circle'
    
    def create_trace_data(self, max_generation: Optional[int] = None, 
                         selected_only: bool = False) -> Tuple[List, List, List, List, List, List, List]:
        """
        Crea los datos para el trace de Plotly en 3D
        
        Returns:
            Tupla con (x_all, y_all, z_all, text_all, symbol_all, colors_filtered, custom_data)
        """
        x_all = []
        y_all = []
        z_all = []
        text_all = []
        symbol_all = []
        colors_filtered = []
        custom_data = []
        self.deployed_indices = []
        
        excluded_generations = [int(float(g)) for g in self.removed_rows]
        
        for index, item in enumerate(self.parsed_data):
            generation = self.generations[index]
            
            # Filtros
            if max_generation is not None and generation > max_generation:
                if generation not in self.manual_selected_generations:
                    continue
            
            if selected_only and str(int(generation)) not in self.selected_rows:
                continue
            
            if int(generation) in excluded_generations:
                continue
            
            if generation in self.removed_generations:
                continue
            
            data = item[0]  # [comp1, comp2, comp3]
            train_cr = self.train_values[index]
            test_cr = self.test_values[index]
            size_cr = self.size_values[index]
            expre_cr = self.expressions[index]
            ID = self.IDs[index]
            
            # Guardar indices desplegados
            self.deployed_indices.append(index)
            
            x_all.append(data[0])
            y_all.append(data[1])
            z_all.append(data[2])
            
            # Generar texto para hover
            text = self._generate_hover_text(generation, train_cr, test_cr, size_cr, expre_cr)
            text_all.append(text)
            custom_data.append([generation, ID])
            
            # Obtener simbolo
            symbol = self.get_symbol_for_generation(generation)
            symbol_all.append(symbol)
            
            # Colores
            colors_filtered.append(self.colors[index])
        
        return x_all, y_all, z_all, text_all, symbol_all, colors_filtered, custom_data
    
    def _generate_hover_text(self, generation: float, train: Optional[float], 
                            test: Optional[float], size: Optional[int], 
                            expression: Optional[str]) -> str:
        """Genera el texto de hover para un punto"""
        if generation == -1:
            text = "Target Value"
        elif generation == -2:
            text = "Initial Population"
        elif generation == -3:
            text = "Random Trees"
        elif generation == -5:
            text = "Best Individual"
        else:
            text = f"Generation: {int(generation)}"
        
        extra_info = ""
        if generation != -1:
            if train is not None and not np.isnan(train):
                extra_info += f"<br>Training: {train:.4f}"
            if test is not None and not np.isnan(test):
                extra_info += f"<br>Validation: {test:.4f}"
            if size is not None and not np.isnan(size):
                if isinstance(size, int):
                    extra_info += f"<br>Size: {size}"
                else:
                    extra_info += f"<br>Size: {size:.4f}"
            if not self.config.hide_symbolic and expression is not None and expression != "" and expression != "None":
                extra_info += f"<br>Expression: {expression}"
        
        return text + extra_info
    
    def create_figure(self, x_data: List, y_data: List, z_data: List, text_data: List, 
                     symbol_data: List, colors: List, custom_data: List,
                     marker_size: Optional[List] = None) -> go.Figure:
        """Crea una figura de Plotly 3D con los datos proporcionados"""
        if marker_size is None:
            if self.cambio_escala:
                marker_size = [self.guarda_default_sizes[idx] if idx < len(self.guarda_default_sizes) else self.config.point_size 
                              for idx in self.deployed_indices]
            else:
                marker_size = [self.config.point_size] * len(x_data)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter3d(
            x=x_data,
            y=y_data,
            z=z_data,
            mode='markers',
            marker=dict(
                size=marker_size,
                color=colors,
                symbol=symbol_data,
                line=dict(width=0),
                opacity=1.0
            ),
            text=text_data,
            hoverinfo='text',
            customdata=custom_data,
            name='3D Projections of Semantic Space',
            showlegend=False
        ))
        
        # Calcular posicion de la camara
        camera_x = np.cos(self.rotation['y']) * np.cos(self.rotation['x']) * (self.config.camera_distance / 500)
        camera_y = np.sin(self.rotation['y']) * np.cos(self.rotation['x']) * (self.config.camera_distance / 500)
        camera_z = np.sin(self.rotation['x']) * (self.config.camera_distance / 500)
            
        fig.update_layout(
            title=dict(
                text='3D Projections of Semantic Space',
                font=dict(size=36, family="Times New Roman, serif", color='white')
            ),
            scene=dict(
                xaxis=dict(
                    title=dict(
                        text='Component 1',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                yaxis=dict(
                    title=dict(
                        text='Component 2',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                zaxis=dict(
                    title=dict(
                        text='Component 3',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                camera=dict(
                    eye=dict(x=camera_x, y=camera_y, z=camera_z)
                ),
                bgcolor='rgba(0,0,0,0)'
            ),
            hovermode='closest',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white')
        )
        
        return fig

    def create_animated_figure(self) -> go.Figure:
        """Crea una figura de Plotly 3D con animacion nativa integrada"""
        # Agrupar datos por generacion
        generations_data = {}
        
        for index, item in enumerate(self.parsed_data):
            generation = int(self.generations[index])
            
            if generation not in generations_data:
                generations_data[generation] = {
                    'x': [], 'y': [], 'z': [], 'text': [], 'symbol': [], 
                    'color': [], 'custom': [], 'indices': []
                }
            
            data = item[0]
            train_cr = self.train_values[index]
            test_cr = self.test_values[index]
            size_cr = self.size_values[index]
            expre_cr = self.expressions[index]
            ID = self.IDs[index]
            
            generations_data[generation]['x'].append(data[0])
            generations_data[generation]['y'].append(data[1])
            generations_data[generation]['z'].append(data[2])
            generations_data[generation]['text'].append(
                self._generate_hover_text(generation, train_cr, test_cr, size_cr, expre_cr)
            )
            generations_data[generation]['symbol'].append(
                self.get_symbol_for_generation(generation)
            )
            generations_data[generation]['color'].append(self.colors[index])
            generations_data[generation]['custom'].append([generation, ID])
            generations_data[generation]['indices'].append(index)
        
        # Ordenar generaciones
        all_gens = sorted(generations_data.keys())
        negative_gens = [g for g in all_gens if g < 0]
        positive_gens = [g for g in all_gens if g >= 0]
        
        # Crear frames
        frames = []
        
        # Inicializar con special items
        cumulative_x = []
        cumulative_y = []
        cumulative_z = []
        cumulative_text = []
        cumulative_symbol = []
        cumulative_color = []
        cumulative_custom = []
        cumulative_sizes = []

        # Agregar special items a todos los frames
        for neg_gen in negative_gens:
            cumulative_x.extend(generations_data[neg_gen]['x'])
            cumulative_y.extend(generations_data[neg_gen]['y'])
            cumulative_z.extend(generations_data[neg_gen]['z'])
            cumulative_text.extend(generations_data[neg_gen]['text'])
            cumulative_symbol.extend(generations_data[neg_gen]['symbol'])
            cumulative_color.extend(generations_data[neg_gen]['color'])
            cumulative_custom.extend(generations_data[neg_gen]['custom'])
            # Usar tamaños según escala actual
            for idx in generations_data[neg_gen]['indices']:
                if self.cambio_escala and idx < len(self.guarda_default_sizes):
                    cumulative_sizes.append(self.guarda_default_sizes[idx])
                else:
                    cumulative_sizes.append(self.config.point_size)

        # Crear frames solo para generaciones positivas
        for gen in positive_gens:
            cumulative_x.extend(generations_data[gen]['x'])
            cumulative_y.extend(generations_data[gen]['y'])
            cumulative_z.extend(generations_data[gen]['z'])
            cumulative_text.extend(generations_data[gen]['text'])
            cumulative_symbol.extend(generations_data[gen]['symbol'])
            cumulative_color.extend(generations_data[gen]['color'])
            cumulative_custom.extend(generations_data[gen]['custom'])
            # Usar tamaños según escala actual
            for idx in generations_data[gen]['indices']:
                if self.cambio_escala and idx < len(self.guarda_default_sizes):
                    cumulative_sizes.append(self.guarda_default_sizes[idx])
                else:
                    cumulative_sizes.append(self.config.point_size)
            
            frame = go.Frame(
                data=[go.Scatter3d(
                    x=cumulative_x.copy(),
                    y=cumulative_y.copy(),
                    z=cumulative_z.copy(),
                    mode='markers',
                    marker=dict(
                        size=cumulative_sizes.copy(),
                        color=cumulative_color.copy(),
                        symbol=cumulative_symbol.copy(),
                        line=dict(width=0),
                        opacity=1.0
                    ),
                    text=cumulative_text.copy(),
                    hoverinfo='text',
                    customdata=cumulative_custom.copy(),
                    showlegend=False
                )],
                name=str(gen),
                layout=go.Layout(
                    title_text=f'3D Projections of Semantic Space (Generation {gen})'
                )
            )
            frames.append(frame)
        
        # Crear figura inicial con special items
        initial_x = []
        initial_y = []
        initial_z = []
        initial_text = []
        initial_symbol = []
        initial_color = []
        initial_custom = []
        initial_sizes = []

        for gen in negative_gens:
            initial_x.extend(generations_data[gen]['x'])
            initial_y.extend(generations_data[gen]['y'])
            initial_z.extend(generations_data[gen]['z'])
            initial_text.extend(generations_data[gen]['text'])
            initial_symbol.extend(generations_data[gen]['symbol'])
            initial_color.extend(generations_data[gen]['color'])
            initial_custom.extend(generations_data[gen]['custom'])
            for idx in generations_data[gen]['indices']:
                if self.cambio_escala and idx < len(self.guarda_default_sizes):
                    initial_sizes.append(self.guarda_default_sizes[idx])
                else:
                    initial_sizes.append(self.config.point_size)

        if positive_gens:
            first_gen = positive_gens[0]
            initial_x.extend(generations_data[first_gen]['x'])
            initial_y.extend(generations_data[first_gen]['y'])
            initial_z.extend(generations_data[first_gen]['z'])
            initial_text.extend(generations_data[first_gen]['text'])
            initial_symbol.extend(generations_data[first_gen]['symbol'])
            initial_color.extend(generations_data[first_gen]['color'])
            initial_custom.extend(generations_data[first_gen]['custom'])
            for idx in generations_data[first_gen]['indices']:
                if self.cambio_escala and idx < len(self.guarda_default_sizes):
                    initial_sizes.append(self.guarda_default_sizes[idx])
                else:
                    initial_sizes.append(self.config.point_size)

        fig = go.Figure(
            data=[go.Scatter3d(
                x=initial_x,
                y=initial_y,
                z=initial_z,
                mode='markers',
                marker=dict(
                    size=initial_sizes,
                    color=initial_color,
                    symbol=initial_symbol,
                    line=dict(width=0),
                    opacity=1.0
                ),
                text=initial_text,
                hoverinfo='text',
                customdata=initial_custom,
                showlegend=False
            )],
            frames=frames
        )
        
        # Calcular posicion de la camara
        camera_x = np.cos(self.rotation['y']) * np.cos(self.rotation['x']) * (self.config.camera_distance / 500)
        camera_y = np.sin(self.rotation['y']) * np.cos(self.rotation['x']) * (self.config.camera_distance / 500)
        camera_z = np.sin(self.rotation['x']) * (self.config.camera_distance / 500)
        
        # Configurar layout con controles de animacion
        fig.update_layout(
            title=dict(
                text='3D Projections of Semantic Space',
                font=dict(size=36, family="Times New Roman, serif", color='white')
            ),
            scene=dict(
                xaxis=dict(
                    title=dict(
                        text='Component 1',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                yaxis=dict(
                    title=dict(
                        text='Component 2',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                zaxis=dict(
                    title=dict(
                        text='Component 3',
                        font=dict(size=20, family="Times New Roman, serif", color='white')
                    ),
                    gridcolor='rgba(255,255,255,0.1)',
                    showbackground=True,
                    backgroundcolor='rgba(30,30,30,0.5)'
                ),
                camera=dict(
                    eye=dict(x=camera_x, y=camera_y, z=camera_z)
                ),
                bgcolor='rgba(0,0,0,0)'
            ),
            hovermode='closest',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            updatemenus=[{
                'type': 'buttons',
                'showactive': False,
                'buttons': [
                    {
                        'label': 'Play',
                        'method': 'animate',
                        'args': [None, {
                            'frame': {'duration': 100, 'redraw': True},
                            'fromcurrent': True,
                            'mode': 'immediate',
                            'transition': {'duration': 50}
                        }]
                    },
                    {
                        'label': 'Pause',
                        'method': 'animate',
                        'args': [[None], {
                            'frame': {'duration': 0, 'redraw': False},
                            'mode': 'immediate',
                            'transition': {'duration': 0}
                        }]
                    }
                ],
                'direction': 'left',
                'pad': {'r': 10, 't': 87},
                'x': 0.1,
                'xanchor': 'right',
                'y': 0,
                'yanchor': 'top'
            }],
            sliders=[{
                'active': 0,
                'yanchor': 'top',
                'y': 0,
                'xanchor': 'left',
                'currentvalue': {
                    'prefix': 'Generation: ',
                    'visible': True,
                    'xanchor': 'right'
                },
                'pad': {'b': 10, 't': 50},
                'len': 0.9,
                'x': 0.1,
                'steps': [
                    {
                        'args': [[f.name], {
                            'frame': {'duration': 0, 'redraw': True},
                            'mode': 'immediate',
                            'transition': {'duration': 0}
                        }],
                        'method': 'animate',
                        'label': str(gen)
                    }
                    for gen, f in zip(positive_gens, frames)
                ]
            }]
        )
        
        return fig
    
    def create_evolution_trace(self) -> Optional[go.Scatter3d]:
        """Crea el trace para la evolucion de la mejor solucion en 3D"""
        if not self.values2 or all(v is None or (isinstance(v, float) and np.isnan(v)) for v in self.values2):
            return None
        
        x2 = []
        y2 = []
        z2 = []
        num = []
        
        for index in range(len(self.parsed_data)):
            data = self.parsed_data[index]
            data_values2 = data[1]
            generation2 = data[3]
            
            # Validar datos
            if (data_values2 is None or 
                len(data_values2) < 3 or 
                np.isnan(data_values2[0]) or 
                np.isnan(data_values2[1]) or 
                np.isnan(data_values2[2])):
                continue
            
            x2.append(data_values2[0])
            y2.append(data_values2[1])
            z2.append(data_values2[2])
            num.append(f"Generation: {int(generation2)}")
        
        if not x2 or len(x2) < 2:
            return None
        
        trace = go.Scatter3d(
            x=x2,
            y=y2,
            z=z2,
            mode='markers+lines',
            marker=dict(
                size=5,  # Reducido de 10 a 5 para ser más discreto
                symbol='x',
                color='rgba(0, 0, 0, 0.7)',  # Negro con 70% opacidad
                line=dict(width=0),
                opacity=0.7  # 70% de opacidad para ser más sutil
            ),
            line=dict(color='rgba(0, 0, 0, 0.5)', width=1.5),  # Línea más delgada y semi-transparente
            text=num,
            hoverinfo='text',
            name='Evolution of Best Solution',
            showlegend=False
        )
        
        return trace
    
    def create_evolution_trace_animated_3d(self):
        """
        Crea una animación 3D automática punto por punto
        """
        import plotly.graph_objects as go
        import numpy as np

        if not self.values2 or all(v is None or (isinstance(v, float) and np.isnan(v)) for v in self.values2):
            return None

        x2, y2, z2, num = [], [], [], []
        for index in range(len(self.parsed_data)):
            data = self.parsed_data[index]
            data_values2 = data[1]
            generation2 = data[3]
            if (data_values2 is None or len(data_values2) != 3 or
                np.isnan(data_values2[0]) or np.isnan(data_values2[1]) or np.isnan(data_values2[2])):
                continue
            x2.append(data_values2[0])
            y2.append(data_values2[1])
            z2.append(data_values2[2])
            num.append(f"Generation: {int(generation2)}")

        if not x2:
            return None

        # trace inicial
        trace_init = go.Scatter3d(
            x=[x2[0]], y=[y2[0]], z=[z2[0]],
            mode="markers+lines",
            marker=dict(size=5, symbol="x", color="black", opacity=0.8),
            line=dict(color="black", width=2),
            showlegend=False
        )

        # frames
        frames = [
            go.Frame(
                data=[go.Scatter3d(
                    x=x2[:k+1],
                    y=y2[:k+1],
                    z=z2[:k+1],
                    mode="markers+lines",
                    marker=dict(size=5, symbol="x", color="black", opacity=0.8),
                    line=dict(color="black", width=2)
                )],
                name=str(k)
            )
            for k in range(1, len(x2))
        ]

        fig = go.Figure(data=[trace_init], frames=frames)

        fig.update_layout(
            scene=dict(
                xaxis=dict(title="X"),
                yaxis=dict(title="Y"),
                zaxis=dict(title="Z")
            ),
            margin=dict(l=0, r=0, t=20, b=0),
            showlegend=False,
            updatemenus=[{
                "type": "buttons",
                "showactive": False,
                "buttons": [
                    {
                        "label": "",
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": 200, "redraw": True},
                                "fromcurrent": True,
                                "mode": "immediate"
                            }
                        ]
                    }
                ],
                "x": -100, "y": -100
            }],
            sliders=[{
                "visible": False
            }]
        )

        return fig


    def create_convergence_plot(self) -> Optional[go.Figure]:
        """Crea el grafico de convergencia (igual que en 2D)"""
        if not any(v is not None and not np.isnan(v) for v in self.train_values if v is not None):
            return None
        
        if not any(v is not None and not np.isnan(v) for v in self.is_best_values if v is not None):
            return None
        
        valid_data = []
        for i, gen in enumerate(self.generations):
            if (self.is_best_values[i] == 1 and 
                gen >= 0 and 
                self.train_values[i] is not None and 
                not np.isnan(gen) and 
                not np.isnan(self.train_values[i])):
                valid_data.append({
                    'x': gen,
                    'y': self.train_values[i],
                    'color': self.colors[i] if i < len(self.colors) else 'blue',
                    'text': f"Generation: {int(gen)}, Fitness: {self.train_values[i]:.4f}",
                    'id': self.IDs[i]
                })
        
        if not valid_data:
            return None
        
        fig = go.Figure()
        
        # Agregar segmentos de linea con colores individuales
        for i in range(len(valid_data) - 1):
            fig.add_trace(go.Scatter(
                x=[valid_data[i]['x'], valid_data[i + 1]['x']],
                y=[valid_data[i]['y'], valid_data[i + 1]['y']],
                mode='lines',
                line=dict(color=valid_data[i]['color'], width=3),
                hoverinfo='none',
                showlegend=False
            ))
        
        # Agregar puntos
        fig.add_trace(go.Scatter(
            x=[d['x'] for d in valid_data],
            y=[d['y'] for d in valid_data],
            mode='markers',
            marker=dict(
                color=[d['color'] for d in valid_data],
                size=8
            ),
            text=[d['text'] for d in valid_data],
            hoverinfo='text',
            customdata=[d['id'] for d in valid_data],
            name='Convergence Points',
            showlegend=False
        ))
                
        fig.update_layout(
            title=dict(
                text='Convergence',
                font=dict(size=36, family="Times New Roman, serif", color='white')
            ),
            xaxis=dict(
                title=dict(
                    text='Generation',
                    font=dict(size=29, family="Times New Roman, serif", color='white')
                ),
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            yaxis=dict(
                title=dict(
                    text='Fitness',
                    font=dict(size=29, family="Times New Roman, serif", color='white')
                ),
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            hovermode='closest',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white')
        )
        
        self.plot_initialized_convergence = True
        
        return fig
    
    def adjust_point_sizes(self, normalized_values: List[float]) -> List[float]:
        """Ajusta los tamanos de los puntos basandose en valores normalizados"""
        size_max = 20
        size_min = 8
        
        sizes = [size_min + (size_max - size_min) * value 
                for value in normalized_values if value is not None and not np.isnan(value)]
        
        return sizes
    
    def change_scale(self, scale_type: str):
        """Cambia la escala de visualizacion"""
        self.config.scale_mode = scale_type
        
        if scale_type == 'training' and self._is_array_complete(self.train_normalized_values):
            self.cambio_escala = True
            normalized_values = self.train_normalized_values
        elif scale_type == 'validation' and self._is_array_complete(self.test_normalized_values):
            self.cambio_escala = True
            normalized_values = self.test_normalized_values
        elif scale_type == 'size' and self._is_array_complete(self.size_normalized_values):
            self.cambio_escala = True
            normalized_values = self.size_normalized_values
        else:
            self.cambio_escala = False
            self.default_sizes = [self.config.point_size] * (len(self.parsed_data) + 3)
            self.guarda_default_sizes = self.default_sizes.copy()
            return
        
        self.default_sizes = self.adjust_point_sizes(normalized_values)
        self.guarda_default_sizes = self.default_sizes.copy()
    
    def get_unique_generations(self) -> List[int]:
        """Obtiene lista de generaciones unicas ordenadas"""
        unique_gens = sorted(list(set([int(g) for g in self.generations if g >= 0])))
        return unique_gens
    
    def can_show_convergence(self) -> bool:
        """Verifica si se puede mostrar el grafico de convergencia"""
        if not self.train_values or not self.is_best_values:
            return False
        
        has_valid_train = any(v is not None and not np.isnan(v) for v in self.train_values)
        has_valid_best = any(v is not None and not np.isnan(v) for v in self.is_best_values)
        
        return has_valid_train and has_valid_best
    
    def get_statistics(self) -> Dict:
        """Calcula estadisticas de los datos"""
        valid_train = [t for t in self.train_values if t is not None and not np.isnan(t)]
        valid_test = [t for t in self.test_values if t is not None and not np.isnan(t)]
        
        stats = {
            'total_individuals': len(self.IDs),
            'total_generations': self.how_many_generations,
            'dimensions': 3,
            'best_fitness': min(valid_train) if valid_train else None,
            'worst_fitness': max(valid_train) if valid_train else None,
            'mean_fitness': sum(valid_train) / len(valid_train) if valid_train else None,
            'std_fitness': np.std(valid_train) if len(valid_train) > 1 else None,
            'has_test_data': len(valid_test) > 0,
            'has_size_data': any(s is not None for s in self.size_values),
            'has_expressions': any(e is not None and e != '' for e in self.expressions)
        }
        
        return stats
    
    def update_camera_rotation(self, x_rotation: float, y_rotation: float):
        """Actualiza la rotacion de la camara"""
        self.rotation['x'] = x_rotation
        self.rotation['y'] = y_rotation
    
    def reset_camera(self):
        """Resetea la posicion de la camara"""
        self.rotation = {'x': 0, 'y': 0}
    
    def toggle_auto_rotate(self):
        """Alterna la rotacion automatica"""
        self.config.auto_rotate = not self.config.auto_rotate
    
    def update_config(self, **kwargs):
        """Actualiza la configuracion 3D"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

def is_3d(self) -> bool:
    """Verifica si la visualización es 3D"""
    return hasattr(self, 'values3') and self.values3 is not None and len(self.values3) > 0

def get_mode(self) -> str:
    """Obtiene el modo de visualización"""
    return "3d" if self.is_3d() else "2d"

def has_evolution_data(self) -> bool:
    """Verifica si hay datos de evolución disponibles"""
    if not hasattr(self, 'values2') or not self.values2:
        return False
    
    valid_points = 0
    for i in range(min(len(self.parsed_data), len(self.values2))):
        if (self.values2[i] is not None and 
            not any(np.isnan(v) for v in self.values2[i] if hasattr(v, '__float__'))):
            valid_points += 1
    
    return valid_points >= 2
