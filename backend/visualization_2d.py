#visualization_2d.py
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from typing import List, Tuple, Dict, Optional, Set
import time
from dataclasses import dataclass, field

@dataclass
class AnimationState:
    """Estado de la animación"""
    playing: bool = False
    paused: bool = False
    current_index: int = 0

@dataclass
class VisualizationConfig:
    """Configuración de la visualización"""
    table_selection_mode: bool = False
    hover_enabled: bool = True
    hide_symbolic: bool = False
    show_convergence: bool = False
    current_color_map: str = 'spectrum'
    scale_mode: str = 'default'  # 'default', 'training', 'validation', 'size'

class Visualization2D:
    """
    Clase completa para manejar la visualización 2D de GSGP Semantic Space
    Traducción COMPLETA del código JavaScript visualization-2d.js a Python
    """
    
    def __init__(self):
        # Datos principales
        self.parsed_data = []
        self.values = []
        self.values2 = []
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
        
        # Variables de control
        self.how_many_generations = 0
        self.first_positive = None
        self.second_positive = None
        self.plot_initialized = False
        self.plot_initialized_convergence = False
        self.upload_file = False
        
        # Colores y visualización
        self.colors = []
        self.default_sizes = []
        self.guarda_default_sizes = []
        
        # Estados y modos
        self.animation_state = AnimationState()
        self.config = VisualizationConfig()
        
        # Selección y filtros
        self.selected_rows: Set[str] = set()
        self.removed_rows: List[str] = []
        self.manual_selected_generations: Set[int] = set()
        self.removed_generations: Set[int] = set()
        
        # Trace y elementos gráficos
        self.trace = None
        self.trace_convergence = []
        self.trace_evolution = None
        self.last_trace_exist = False
        self.last_values_loaded = False
        
        # Control de funciones
        self.last_function_called = 0  # 0=none, 1=play, 2=showAll, 3=updateSlider, 4=updateG2
        self.control = False  # Indica si estamos en modo control (slider activo)
        self.show_all_active = False
        self.first_click = True
        self.cambio_escala = False
        self.modo = None  # 'A' para animación, 'B' para estático
        
        # Columnas activas por defecto
        self.cols_active = [0, 0, 0, 0, 0, 0, 0, 0]
        
        # Símbolos por generación
        self.symbol_all = []
        
        # Datos desplegados actualmente
        self.deployed_indices = []
        
    def reset_all(self):
        """Resetea todas las variables a su estado inicial"""
        self.__init__()
    
    def process_csv_data(self, csv_data: pd.DataFrame, cols_active: List[int]) -> bool:
        """
        Procesa los datos del CSV cargado
        
        Args:
            csv_data: DataFrame con los datos del CSV
            cols_active: Lista de columnas activas [isBest, train, trainNorm, test, testNorm, size, sizeNorm, expression]
            
        Returns:
            bool: True si el procesamiento fue exitoso
        """
        try:
            self.cols_active = cols_active
            
            # Resetear datos previos pero mantener configuración
            self._reset_data()
            
            # Validar columnas
            num_columns = len(csv_data.columns)
            if not self._validate_cols_active(cols_active, num_columns):
                return False
            
            # Procesar cada fila del CSV
            id_counter = 0
            for idx, row in csv_data.iterrows():
                # Extraer valores básicos (componentes 1 y 2, generación)
                comp1 = float(row.iloc[0])
                comp2 = float(row.iloc[1])
                generation = float(row.iloc[2])

                data_values = [comp1, comp2]

                # Extraer valores adicionales para evolución si están disponibles
                evo1 = float(row.iloc[3]) if len(row) > 3 else np.nan
                evo2 = float(row.iloc[4]) if len(row) > 4 else np.nan
                generation2 = float(row.iloc[5]) if len(row) > 5 else np.nan

                data_values2 = [evo1, evo2]
                
                # Extraer columnas opcionales según cols_active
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
                
                # Guardar componentes como valores simples (NO como el último elemento de lista)
                self.values.append(data_values[0])  # Componente 1
                self.values2.append(data_values[1])  # Componente 2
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
            print(f"Error procesando CSV: {e}")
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
        """Valida que las columnas activas estén dentro del rango"""
        for i, col in enumerate(cols_active):
            if col != 0 and col >= num_columns:
                print(f"Advertencia: Columna {col} fuera de rango (max: {num_columns-1})")
                cols_active[i] = 0
        return True
    
    def _reset_data(self):
        """Resetea solo los datos, manteniendo configuración"""
        self.parsed_data = []
        self.values = []
        self.values2 = []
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
        self.animation_state.current_index = 0
        self.plot_initialized = False
        self.selected_rows.clear()
        self.removed_rows.clear()
        self.manual_selected_generations.clear()
        self.removed_generations.clear()
    
    def _calculate_generation_info(self):
        """Calcula información sobre las generaciones"""
        valid_generations = [g for g in self.generations if isinstance(g, (int, float)) and not np.isnan(g) and g > 0]
        if valid_generations:
            self.how_many_generations = int(max(valid_generations))
        
        self._find_first_second_positive()
    
    def _find_first_second_positive(self):
        """Encuentra la primera y segunda generación positiva diferente"""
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
        """Inicializa los tamaños por defecto"""
        self.default_sizes = [8] * (len(self.parsed_data) + 3)
        self.guarda_default_sizes = self.default_sizes.copy()
    
    def _fill_missing_normalized_values(self):
        """Rellena valores faltantes en arrays normalizados con el promedio"""
        def fill_array(arr, name):
            valid_values = [v for i, v in enumerate(arr) if v is not None and not np.isnan(v) and self.generations[i] > 0]
            if not valid_values:
                return
            
            avg = (min(valid_values) + max(valid_values)) / 2
            
            for i in range(len(arr)):
                if self.generations[i] < 0:
                    if arr[i] is None or np.isnan(arr[i]):
                        arr[i] = avg
                        print(f"{name}[{i}] rellenado con promedio {avg}")
        
        # Rellenar solo si el array está completo para generaciones positivas
        if self._is_array_complete(self.train_normalized_values):
            fill_array(self.train_normalized_values, "train_normalized")
        
        if self._is_array_complete(self.test_normalized_values):
            fill_array(self.test_normalized_values, "test_normalized")
        
        if self._is_array_complete(self.size_normalized_values):
            fill_array(self.size_normalized_values, "size_normalized")
    
    def _is_array_complete(self, arr: List) -> bool:
        """Verifica si un array tiene todos los valores completos para generaciones positivas"""
        for i, gen in enumerate(self.generations):
            if isinstance(gen, (int, float)) and gen > 0:
                if i >= len(arr) or arr[i] is None or np.isnan(arr[i]):
                    return False
        return True
    
    def generate_colors(self, generations: List[float]) -> List[str]:
        """
        Genera colores para cada generación según el mapa de colores actual
        
        Args:
            generations: Lista de generaciones
            
        Returns:
            Lista de colores en formato string
        """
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
            # Colores especiales para generaciones clave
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
                    # Usar espectro HSL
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
                    # Usar mapa de colores predefinido
                    color_array = color_maps.get(self.config.current_color_map, color_maps['viridis'])
                    block_index = int(generation / step)
                    color_index = round((block_index / total_blocks) * (len(color_array) - 1)) if total_blocks > 0 else 0
                    color_index = min(color_index, len(color_array) - 1)
                    color = color_array[color_index]
            
            colors.append(color)
        
        return colors
    
    def update_color_map(self, new_color_map: str):
        """
        Actualiza el mapa de colores y regenera los colores
        
        Args:
            new_color_map: Nombre del nuevo mapa de colores
        """
        self.config.current_color_map = new_color_map
        self.colors = self.generate_colors(self.generations)
    
    def get_symbol_for_generation(self, generation: float) -> str:
        """
        Retorna el símbolo correspondiente a una generación
        
        Args:
            generation: Número de generación
            
        Returns:
            Símbolo de Plotly
        """
        if generation == -1:
            return 'x'
        elif generation == -2:
            return 'triangle-up'
        elif generation == -3:
            return 'triangle-down'
        elif generation == -5:
            return 'star'
        else:
            return 'circle'
    
    def adjust_point_sizes(self, normalized_values: List[float]) -> List[float]:
        """
        Ajusta los tamaños de los puntos basándose en valores normalizados
        
        Args:
            normalized_values: Lista de valores normalizados
            
        Returns:
            Lista de tamaños ajustados
        """
        size_max = 20
        size_min = 8
        
        sizes = [size_min + (size_max - size_min) * value 
                for value in normalized_values if value is not None and not np.isnan(value)]
        
        return sizes
    
    def change_scale(self, scale_type: str):
        """
        Cambia la escala de visualización
        
        Args:
            scale_type: 'default', 'training', 'validation', o 'size'
        """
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
            # Restaurar a default
            self.cambio_escala = False
            self.default_sizes = [8] * (len(self.parsed_data) + 3)
            self.guarda_default_sizes = self.default_sizes.copy()
            return
        
        # Ajustar tamaños según valores normalizados
        self.default_sizes = self.adjust_point_sizes(normalized_values)
        self.guarda_default_sizes = self.default_sizes.copy()
    
    def create_trace_data(self, max_generation: Optional[int] = None, 
                         selected_only: bool = False) -> Tuple[List, List, List, List, List, List]:
        """
        Crea los datos para el trace de Plotly
        
        Args:
            max_generation: Generación máxima a mostrar (None = todas)
            selected_only: Si True, solo muestra generaciones seleccionadas
            
        Returns:
            Tupla con (x_all, y_all, text_all, symbol_all, colors_filtered, custom_data)
        """
        x_all = []
        y_all = []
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
            
            data = item[0]
            train_cr = self.train_values[index]
            test_cr = self.test_values[index]
            size_cr = self.size_values[index]
            expre_cr = self.expressions[index]
            ID = self.IDs[index]
            
            # Asegurar que sean listas
            x_data = [data[0]] if not isinstance(data[0], list) else data[0]
            y_data = [data[1]] if not isinstance(data[1], list) else data[1]
            
            # Guardar índices desplegados
            for _ in x_data:
                self.deployed_indices.append(index)
            
            x_all.extend(x_data)
            y_all.extend(y_data)
            
            # Generar texto para hover
            for _ in x_data:
                text = self._generate_hover_text(generation, train_cr, test_cr, size_cr, expre_cr)
                text_all.append(text)
                custom_data.append([generation, ID])
            
            # Obtener símbolo
            symbol = self.get_symbol_for_generation(generation)
            symbol_all.extend([symbol] * len(x_data))
            
            # Colores
            colors_filtered.extend([self.colors[index]] * len(x_data))
        
        return x_all, y_all, text_all, symbol_all, colors_filtered, custom_data
    
    def _generate_hover_text(self, generation: float, train: Optional[float], 
                            test: Optional[float], size: Optional[int], 
                            expression: Optional[str]) -> str:
        """
        Genera el texto de hover para un punto
        
        Args:
            generation: Número de generación
            train: Valor de training
            test: Valor de test/validation
            size: Tamaño del modelo
            expression: Expresión simbólica
            
        Returns:
            Texto formateado para hover
        """
        # Texto base según generación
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
        
        # Agregar información adicional si está disponible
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
    
    def create_figure(self, x_data: List, y_data: List, text_data: List, 
                     symbol_data: List, colors: List, custom_data: List,
                     marker_size: Optional[List] = None) -> go.Figure:
        """
        Crea una figura de Plotly con los datos proporcionados
        
        Args:
            x_data: Datos del eje X
            y_data: Datos del eje Y
            text_data: Textos de hover
            symbol_data: Símbolos de los marcadores
            colors: Colores de los marcadores
            custom_data: Datos personalizados (generación, ID)
            marker_size: Tamaños de los marcadores (opcional)
            
        Returns:
            Figura de Plotly
        """
        if marker_size is None:
            if self.cambio_escala:
                marker_size = [self.guarda_default_sizes[idx] if idx < len(self.guarda_default_sizes) else 8 
                              for idx in self.deployed_indices]
            else:
                marker_size = [8] * len(x_data)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=x_data,
            y=y_data,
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
            name='2D Projections of Semantic Space',
            showlegend=False
        ))
            
        fig.update_layout(
            title=dict(
                text='2D Projections of Semantic Space',
                font=dict(size=36, family="Times New Roman, serif", color='white')
            ),
            xaxis=dict(
                title=dict(
                    text='Component 1',
                    font=dict(size=29, family="Times New Roman, serif", color='white')
                ),
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            yaxis=dict(
                title=dict(
                    text='Component 2',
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
        
        return fig

    def create_animated_figure(self) -> go.Figure:
        """
        Crea una figura de Plotly con animación nativa integrada
        
        Returns:
            Figura de Plotly con slider de animación
        """
        # Agrupar datos por generación
        generations_data = {}
        
        for index, item in enumerate(self.parsed_data):
            generation = int(self.generations[index])
            
            if generation not in generations_data:
                generations_data[generation] = {
                    'x': [], 'y': [], 'text': [], 'symbol': [], 
                    'color': [], 'custom': []
                }
            
            data = item[0]
            train_cr = self.train_values[index]
            test_cr = self.test_values[index]
            size_cr = self.size_values[index]
            expre_cr = self.expressions[index]
            ID = self.IDs[index]
            
            generations_data[generation]['x'].append(data[0])
            generations_data[generation]['y'].append(data[1])
            generations_data[generation]['text'].append(
                self._generate_hover_text(generation, train_cr, test_cr, size_cr, expre_cr)
            )
            generations_data[generation]['symbol'].append(
                self.get_symbol_for_generation(generation)
            )
            generations_data[generation]['color'].append(self.colors[index])
            generations_data[generation]['custom'].append([generation, ID])
        
        # Ordenar generaciones
        all_gens = sorted(generations_data.keys())
        negative_gens = [g for g in all_gens if g < 0]
        positive_gens = [g for g in all_gens if g >= 0]
        sorted_gens = negative_gens + positive_gens  # Negativas primero, luego positivas
        
        # Crear frames para la animación
        frames = []
        
        # Datos acumulativos para cada frame
        # INICIALIZAR con special items
        cumulative_x = []
        cumulative_y = []
        cumulative_text = []
        cumulative_symbol = []
        cumulative_color = []
        cumulative_custom = []

        # Agregar special items a TODOS los frames
        for neg_gen in negative_gens:
            cumulative_x.extend(generations_data[neg_gen]['x'])
            cumulative_y.extend(generations_data[neg_gen]['y'])
            cumulative_text.extend(generations_data[neg_gen]['text'])
            cumulative_symbol.extend(generations_data[neg_gen]['symbol'])
            cumulative_color.extend(generations_data[neg_gen]['color'])
            cumulative_custom.extend(generations_data[neg_gen]['custom'])

        # Crear frames solo para generaciones POSITIVAS
        for gen in positive_gens:
            # Acumular datos hasta esta generación
            cumulative_x.extend(generations_data[gen]['x'])
            cumulative_y.extend(generations_data[gen]['y'])
            cumulative_text.extend(generations_data[gen]['text'])
            cumulative_symbol.extend(generations_data[gen]['symbol'])
            cumulative_color.extend(generations_data[gen]['color'])
            cumulative_custom.extend(generations_data[gen]['custom'])
            
            # Crear frame
            frame = go.Frame(
                data=[go.Scatter(
                    x=cumulative_x.copy(),
                    y=cumulative_y.copy(),
                    mode='markers',
                    marker=dict(
                        size=8,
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
                    title_text=f'2D Projections of Semantic Space (Generation {gen})'
                )
            )
            frames.append(frame)
        
        # Crear figura inicial CON SPECIAL ITEMS
        initial_x = []
        initial_y = []
        initial_text = []
        initial_symbol = []
        initial_color = []
        initial_custom = []

        # Agregar special items (generaciones negativas)
        for gen in negative_gens:
            initial_x.extend(generations_data[gen]['x'])
            initial_y.extend(generations_data[gen]['y'])
            initial_text.extend(generations_data[gen]['text'])
            initial_symbol.extend(generations_data[gen]['symbol'])
            initial_color.extend(generations_data[gen]['color'])
            initial_custom.extend(generations_data[gen]['custom'])

        # Agregar primera generación positiva
        if positive_gens:
            first_gen = positive_gens[0]
            initial_x.extend(generations_data[first_gen]['x'])
            initial_y.extend(generations_data[first_gen]['y'])
            initial_text.extend(generations_data[first_gen]['text'])
            initial_symbol.extend(generations_data[first_gen]['symbol'])
            initial_color.extend(generations_data[first_gen]['color'])
            initial_custom.extend(generations_data[first_gen]['custom'])

        fig = go.Figure(
            data=[go.Scatter(
                x=initial_x,
                y=initial_y,
                mode='markers',
                marker=dict(
                    size=8,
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
        
        # Configurar layout con controles de animación
        fig.update_layout(
            title=dict(
                text='2D Projections of Semantic Space',
                font=dict(size=36, family="Times New Roman, serif", color='white')
            ),
            xaxis=dict(
                title=dict(
                    text='Component 1',
                    font=dict(size=29, family="Times New Roman, serif", color='white')
                ),
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            yaxis=dict(
                title=dict(
                    text='Component 2',
                    font=dict(size=29, family="Times New Roman, serif", color='white')
                ),
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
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
                        'label': '▶ Play',
                        'method': 'animate',
                        'args': [None, {
                            'frame': {'duration': 100, 'redraw': True},
                            'fromcurrent': True,
                            'mode': 'immediate',
                            'transition': {'duration': 50}
                        }]
                    },
                    {
                        'label': '⏸ Pause',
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
                    for gen, f in zip(sorted_gens, frames)
                ]
            }]
        )
        
        return fig 

    def create_evolution_trace(self) -> Optional[go.Scatter]:
        """
        Crea el trace para la evolución de la mejor solución
        
        Returns:
            Trace de Plotly o None si no hay datos válidos
        """
        if not self.values2 or all(v is None or (isinstance(v, float) and np.isnan(v)) for v in self.values2):
            return None
        
        x2 = []
        y2 = []
        num = []
        
        for index in range(len(self.parsed_data)):
            data = self.parsed_data[index]
            data_values2 = data[1]
            generation2 = data[3]
            
            # Validar datos
            if (data_values2 is None or 
                len(data_values2) != 2 or 
                np.isnan(data_values2[0]) or 
                np.isnan(data_values2[1])):
                break
            
            x2.append(data_values2[0])
            y2.append(data_values2[1])
            num.append(f"Generation: {int(generation2)}")
        
        if not x2:
            return None
        
        trace = go.Scatter(
            x=x2,
            y=y2,
            mode='markers+lines',
            marker=dict(
                size=10,
                symbol='x',
                color='black',
                line=dict(width=0),
                opacity=1.0
            ),
            line=dict(color='black', width=2),
            text=num,
            hoverinfo='text',
            name='Evolution of Best Solution',
            showlegend=False
        )
        
        return trace
    
    def create_evolution_trace_animated(self):
        """
        Crea una animación 2D automática punto por punto
        """
        import plotly.graph_objects as go
        import numpy as np

        if not self.values2 or all(v is None or (isinstance(v, float) and np.isnan(v)) for v in self.values2):
            return None

        x2, y2, num = [], [], []
        for index in range(len(self.parsed_data)):
            data = self.parsed_data[index]
            data_values2 = data[1]
            generation2 = data[3]
            if (data_values2 is None or len(data_values2) != 2 or 
                np.isnan(data_values2[0]) or np.isnan(data_values2[1])):
                continue
            x2.append(data_values2[0])
            y2.append(data_values2[1])
            num.append(f"Generation: {int(generation2)}")

        if not x2:
            return None

        # trace inicial (primer punto)
        trace_init = go.Scatter(
            x=[x2[0]], y=[y2[0]],
            mode="markers+lines",
            marker=dict(size=10, symbol="x", color="black"),
            line=dict(color="black", width=2),
            showlegend=False
        )

        # frames progresivos (punto a punto)
        frames = [
            go.Frame(
                data=[go.Scatter(
                    x=x2[:k+1],
                    y=y2[:k+1],
                    mode="markers+lines",
                    marker=dict(size=10, symbol="x", color="black"),
                    line=dict(color="black", width=2)
                )],
                name=str(k)
            )
            for k in range(1, len(x2))
        ]

        fig = go.Figure(data=[trace_init], frames=frames)

        # reproducir automáticamente la animación
        fig.update_layout(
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
                                "transition": {"duration": 0},
                                "mode": "immediate"
                            }
                        ]
                    }
                ],
                "x": -100, "y": -100  # escondido
            }],
        )

        # slider oculto (necesario para autoplay)
        fig.update_layout(
            sliders=[{
                "active": 0,
                "steps": [
                    {
                        "method": "animate",
                        "args": [[str(k)], {"frame": {"duration": 0}, "mode": "immediate"}],
                        "label": str(k)
                    }
                    for k in range(1, len(x2))
                ],
                "visible": False
            }]
        )

        return fig


    def create_convergence_plot(self) -> Optional[go.Figure]:
        """
        Crea el gráfico de convergencia
        
        Returns:
            Figura de Plotly o None si no hay datos válidos
        """
        # Validar que tengamos los datos necesarios
        if not any(v is not None and not np.isnan(v) for v in self.train_values if v is not None):
            return None
        
        if not any(v is not None and not np.isnan(v) for v in self.is_best_values if v is not None):
            return None
        
        # Filtrar datos válidos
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
        
        # Agregar segmentos de línea con colores individuales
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
    
    def toggle_table_selection_mode(self):
        """Alterna el modo de selección de tabla"""
        self.config.table_selection_mode = not self.config.table_selection_mode
        
        if not self.config.table_selection_mode:
            # Modo desactivado - limpiar selecciones
            self.selected_rows.clear()
            self.removed_rows.clear()
            self.manual_selected_generations.clear()
    
    def toggle_hover_enabled(self):
        """Alterna el estado del hover"""
        self.config.hover_enabled = not self.config.hover_enabled
    
    def toggle_hide_symbolic(self):
        """Alterna mostrar/ocultar expresiones simbólicas"""
        self.config.hide_symbolic = not self.config.hide_symbolic
    
    def toggle_convergence(self):
        """Alterna mostrar/ocultar gráfico de convergencia"""
        self.config.show_convergence = not self.config.show_convergence
    
    def add_selected_generation(self, generation: int):
        """
        Agrega una generación a la selección manual
        
        Args:
            generation: Número de generación a agregar
        """
        gen_str = str(generation)
        
        if gen_str in self.selected_rows:
            # Ya está seleccionada, removerla
            self.selected_rows.discard(gen_str)
            
            if generation in self.manual_selected_generations:
                self.manual_selected_generations.discard(generation)
                if gen_str not in self.removed_rows:
                    self.removed_rows.append(gen_str)
            else:
                if gen_str in self.removed_rows:
                    self.removed_rows.remove(gen_str)
        else:
            # No está seleccionada, agregarla
            self.selected_rows.add(gen_str)
            
            if gen_str in self.removed_rows:
                self.removed_rows.remove(gen_str)
            else:
                self.manual_selected_generations.add(generation)
    
    def show_all_generations(self):
        """Muestra todas las generaciones"""
        self.show_all_active = True
        self.control = False
        self.first_click = False
        self.last_function_called = 2
        
        # Limpiar selecciones si no estamos en modo tabla
        if not self.config.table_selection_mode:
            self.selected_rows.clear()
            self.removed_rows.clear()
            self.manual_selected_generations.clear()
            self.removed_generations.clear()
            
            # Seleccionar todas las generaciones
            unique_gens = set(self.generations)
            for gen in unique_gens:
                if gen >= 0:
                    self.selected_rows.add(str(int(gen)))
    
    def update_to_generation(self, target_generation: int, table_mode: bool = False):
        """
        Actualiza la visualización hasta una generación específica
        
        Args:
            target_generation: Generación objetivo
            table_mode: Si True, usa el modo de tabla
        """
        self.show_all_active = False
        self.first_click = False
        self.control = True
        
        if table_mode:
            self.last_function_called = 4
            self.config.table_selection_mode = True
        else:
            self.last_function_called = 3
            
            # Actualizar selecciones
            self.selected_rows.clear()
            unique_gens = sorted(list(set([g for g in self.generations if 0 <= g <= target_generation])))
            
            for gen in unique_gens:
                if str(int(gen)) not in self.removed_rows:
                    self.selected_rows.add(str(int(gen)))
    

    def get_current_generation_from_index(self) -> int:
        """
        Obtiene la generación actual basada en el índice de animación
        
        Returns:
            Número de generación correspondiente al índice actual
        """
        if self.animation_state.current_index <= 0:
            return 0
        
        index = min(self.animation_state.current_index - 1, len(self.generations) - 1)
        return int(self.generations[index]) if index < len(self.generations) else 0

    def get_unique_generations(self) -> List[int]:
        """
        Obtiene lista de generaciones únicas ordenadas
        
        Returns:
            Lista de generaciones únicas
        """
        unique_gens = sorted(list(set([int(g) for g in self.generations if g >= 0])))
        return unique_gens
    
    def get_generation_legend_data(self) -> List[Dict]:
        """
        Obtiene datos para crear la leyenda de generaciones
        
        Returns:
            Lista de diccionarios con información de cada generación
        """
        legend_data = []
        unique_gens = list(set(self.generations))
        
        for gen in unique_gens:
            last_index = len(self.generations) - 1 - self.generations[::-1].index(gen)
            
            if gen == -1:
                label = "Target Value"
                symbol = "🗙"
            elif gen == -2:
                label = "Initial Population"
                symbol = "▲"
            elif gen == -3:
                label = "Random Trees"
                symbol = "▼"
            elif gen == -5:
                label = "Best Individual"
                symbol = "★"
            else:
                label = f"Gen.{int(gen)}"
                symbol = "●"
            
            legend_data.append({
                'generation': int(gen),
                'label': label,
                'color': self.colors[last_index] if last_index < len(self.colors) else 'gray',
                'symbol': symbol,
                'is_special': gen < 0
            })
        
        # Ordenar: especiales primero, luego por generación
        legend_data.sort(key=lambda x: (x['generation'] if x['generation'] >= 0 else -1000 + x['generation']))
        
        return legend_data
    
    def can_show_convergence(self) -> bool:
        """
        Verifica si se puede mostrar el gráfico de convergencia
        
        Returns:
            True si hay datos suficientes para convergencia
        """
        if not self.train_values or not self.is_best_values:
            return False
        
        has_valid_train = any(v is not None and not np.isnan(v) for v in self.train_values)
        has_valid_best = any(v is not None and not np.isnan(v) for v in self.is_best_values)
        
        return has_valid_train and has_valid_best
    
    def get_available_scale_modes(self) -> List[str]:
        """
        Obtiene los modos de escala disponibles según los datos
        
        Returns:
            Lista de modos de escala disponibles
        """
        modes = ['default']
        
        if self._is_array_complete(self.train_normalized_values):
            modes.append('training')
        
        if self._is_array_complete(self.test_normalized_values):
            modes.append('validation')
        
        if self._is_array_complete(self.size_normalized_values):
            modes.append('size')
        
        return modes
    
    def get_statistics(self) -> Dict:
        """
        Calcula estadísticas de los datos
        
        Returns:
            Diccionario con estadísticas
        """
        valid_train = [t for t in self.train_values if t is not None and not np.isnan(t)]
        valid_test = [t for t in self.test_values if t is not None and not np.isnan(t)]
        
        stats = {
            'total_individuals': len(self.IDs),
            'total_generations': self.how_many_generations,
            'dimensions': 2,
            'best_fitness': min(valid_train) if valid_train else None,
            'worst_fitness': max(valid_train) if valid_train else None,
            'mean_fitness': sum(valid_train) / len(valid_train) if valid_train else None,
            'std_fitness': np.std(valid_train) if len(valid_train) > 1 else None,
            'has_test_data': len(valid_test) > 0,
            'has_size_data': any(s is not None for s in self.size_values),
            'has_expressions': any(e is not None and e != '' for e in self.expressions)
        }
        
        return stats
    
    def reset_to_defaults(self):
        """Resetea la configuración a valores por defecto"""
        self.config = VisualizationConfig()
        self.cambio_escala = False
        self.default_sizes = [8] * (len(self.parsed_data) + 3)
        self.guarda_default_sizes = self.default_sizes.copy()
        self.selected_rows.clear()
        self.removed_rows.clear()
        self.manual_selected_generations.clear()
        self.removed_generations.clear()
    
    def get_state_summary(self) -> Dict:
        """
        Obtiene un resumen del estado actual
        
        Returns:
            Diccionario con información del estado
        """
        return {
            'data_loaded': self.plot_initialized,
            'total_points': len(self.IDs),
            'generations': self.how_many_generations,
            'animation_playing': self.animation_state.playing,
            'animation_frame': self.animation_state.current_index,
            'color_map': self.config.current_color_map,
            'scale_mode': self.config.scale_mode,
            'table_selection': self.config.table_selection_mode,
            'hover_enabled': self.config.hover_enabled,
            'show_symbolic': not self.config.hide_symbolic,
            'show_convergence': self.config.show_convergence,
            'evolution_loaded': self.last_values_loaded,
            'selected_generations': len(self.selected_rows),
            'removed_generations': len(self.removed_rows)
        }
    
    def export_current_view_data(self) -> pd.DataFrame:
        """
        Exporta los datos de la vista actual como DataFrame
        
        Returns:
            DataFrame con los datos visibles actualmente
        """
        data_dict = {
            'ID': [],
            'Component_1': [],
            'Component_2': [],
            'Generation': [],
            'Training': [],
            'Validation': [],
            'Size': [],
            'Expression': []
        }
        
        for i, item in enumerate(self.parsed_data):
            data_dict['ID'].append(self.IDs[i])
            data_dict['Component_1'].append(item[0][0])
            data_dict['Component_2'].append(item[0][1])
            data_dict['Generation'].append(self.generations[i])
            data_dict['Training'].append(self.train_values[i])
            data_dict['Validation'].append(self.test_values[i])
            data_dict['Size'].append(self.size_values[i])
            data_dict['Expression'].append(self.expressions[i])
        
        return pd.DataFrame(data_dict)


# Funciones auxiliares para uso en Streamlit

def create_color_legend_html(legend_data: List[Dict]) -> str:
    """
    Crea HTML para la leyenda de colores
    
    Args:
        legend_data: Datos de la leyenda de generaciones
        
    Returns:
        String HTML
    """
    html = """
    <style>
    .legend-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }
    .legend-table th {
        background-color: #000;
        color: white;
        padding: 8px;
        border: 1px solid #333;
    }
    .legend-table td {
        padding: 8px;
        border: 1px solid #333;
        text-align: center;
        background-color: #1e293b;
        color: #9ca3af;
    }
    .legend-symbol {
        font-size: 20px;
    }
    .color-cell {
        min-width: 40px;
        min-height: 30px;
    }
    </style>
    <table class="legend-table">
        <thead>
            <tr>
                <th>Items</th>
                <th>Symbol</th>
                <th>Color</th>
            </tr>
        </thead>
        <tbody>
    """
    
    for item in legend_data:
        html += f"""
            <tr>
                <td>{item['label']}</td>
        """
        
        if item['is_special']:
            html += f"""
                <td><span class="legend-symbol" style="color: {item['color']}">{item['symbol']}</span></td>
            """
        else:
            html += f"""
                <td><div class="color-cell" style="background-color: {item['color']}; margin: auto;"></div></td>
            """
        
        html += f"""
                <td><div class="color-cell" style="background-color: {item['color']}"></div></td>
            </tr>
        """
    
    html += """
        </tbody>
    </table>
    """
    
    return html