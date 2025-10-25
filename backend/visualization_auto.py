#visualization_auto.py
import pandas as pd
import numpy as np
from typing import Tuple, Union, Optional
import plotly.graph_objects as go
from visualization_2d import Visualization2D
from visualization_3d import Visualization3D

class VisualizationAuto:
    """
    Clase gestora que detecta automáticamente si usar visualización 2D o 3D
    y delega las operaciones a la clase correspondiente
    """
    
    def __init__(self):
        self.mode = None  # '2D' o '3D'
        self.viz_2d = None
        self.viz_3d = None
        self.active_viz = None
        
    def detect_csv_components(self, csv_data: pd.DataFrame) -> int:
        """
        Detección robusta de componentes 2D vs 3D
        """
        print("\n=== COMPONENT DETECTION ===")
        
        col_names_lower = [str(col).lower().strip() for col in csv_data.columns]
        
        # PASO 1: Buscar explícitamente "Component 3" por nombre
        comp3_keywords = ['component 3', 'comp3', 'pc3', 'component3', 'componente 3']
        
        for i, name in enumerate(col_names_lower):
            if any(kw in name for kw in comp3_keywords):
                print(f"✅ Component 3 found by name: column {i} ({csv_data.columns[i]})")
                return 3
        
        # PASO 2: Análisis estadístico - buscar columna numérica continua después de gen
        # Asumir: Col 0=Comp1, Col 1=Comp2, Col 2=Generation
        # Buscar Component 3 en columnas 3+
        
        excluded_keywords = [
            'generation', 'gen', 'best', 'train', 'test', 'validation', 
            'fitness', 'size', 'expression', 'evolution', 'norm'
        ]
        
        for i in range(3, min(len(csv_data.columns), 15)):
            col_name = col_names_lower[i]
            
            # Saltar si contiene keywords excluidos
            if any(kw in col_name for kw in excluded_keywords):
                continue
            
            # Analizar datos
            sample = csv_data.iloc[:, i].dropna()
            
            if len(sample) < 10:
                continue
            
            # Convertir a numérico
            numeric = pd.to_numeric(sample, errors='coerce')
            valid_ratio = numeric.notna().sum() / len(sample)
            
            if valid_ratio < 0.8:  # Debe ser >80% numérico
                continue
            
            # Verificar si es continuo (no categórico)
            n_unique = numeric.nunique()
            uniqueness = n_unique / len(numeric)
            value_range = numeric.max() - numeric.min()
            
            # Condiciones para ser Component 3:
            # 1. Alta unicidad (>50% valores únicos)
            # 2. Rango significativo (>1.0)
            if uniqueness > 0.5 and value_range > 1.0:
                print(f"✅ Component 3 detected: column {i} ({csv_data.columns[i]})")
                print(f"   Uniqueness: {uniqueness:.2%}, Range: {value_range:.2f}")
                return 3
        
        print("📊 No Component 3 found - using 2D mode")
        return 2
    
    def process_csv_data(self, csv_data: pd.DataFrame, cols_active: list) -> bool:
        """
        Procesa el CSV y crea la visualización apropiada (2D o 3D)
        
        Args:
            csv_data: DataFrame con los datos
            cols_active: Lista de columnas activas
            
        Returns:
            bool: True si fue exitoso
        """
        # Detectar número de componentes
        num_components = self.detect_csv_components(csv_data)
        
        if num_components == 3:
            self.mode = '3D'
            print("📊 Inicializando visualización 3D...")
            self.viz_3d = Visualization3D()
            self.active_viz = self.viz_3d
            success = self.viz_3d.process_csv_data(csv_data, cols_active)
        else:
            self.mode = '2D'
            print("📊 Inicializando visualización 2D...")
            self.viz_2d = Visualization2D()
            self.active_viz = self.viz_2d
            success = self.viz_2d.process_csv_data(csv_data, cols_active)
        
        if success:
            print(f"✅ Visualización {self.mode} inicializada correctamente")
        else:
            print(f"❌ Error inicializando visualización {self.mode}")
        
        return success
    
    def is_2d(self) -> bool:
        """Retorna True si el modo actual es 2D"""
        return self.mode == '2D'
    
    def is_3d(self) -> bool:
        """Retorna True si el modo actual es 3D"""
        return self.mode == '3D'
    
    def get_mode(self) -> Optional[str]:
        """Retorna el modo actual ('2D', '3D' o None)"""
        return self.mode
    
    def get_active_visualization(self) -> Union[Visualization2D, Visualization3D, None]:
        """Retorna la instancia activa de visualización"""
        return self.active_viz
    
    # ===== MÉTODOS DELEGADOS =====
    # Los siguientes métodos delegan la llamada a la visualización activa
    
    def update_color_map(self, color_map: str):
        """Actualiza el mapa de colores"""
        if self.active_viz:
            self.active_viz.update_color_map(color_map)
    
    def create_animated_figure(self):
        """Crea figura animada"""
        if self.active_viz:
            return self.active_viz.create_animated_figure()
        return None
    
    def create_figure(self, *args, **kwargs):
        """Crea figura estática"""
        if self.active_viz:
            return self.active_viz.create_figure(*args, **kwargs)
        return None
    
    def create_trace_data(self, *args, **kwargs):
        """Crea datos de trace"""
        if self.active_viz:
            return self.active_viz.create_trace_data(*args, **kwargs)
        return None
    
    def create_evolution_trace(self):
        """Crea trace de evolución"""
        if self.active_viz:
            return self.active_viz.create_evolution_trace()
        return None
    
    def create_convergence_plot(self):
        """Crea gráfico de convergencia"""
        if self.active_viz:
            return self.active_viz.create_convergence_plot()
        return None
    
    def can_show_convergence(self) -> bool:
        """Verifica si puede mostrar convergencia"""
        if self.active_viz:
            return self.active_viz.can_show_convergence()
        return False
    
    def get_unique_generations(self):
        """Obtiene generaciones únicas"""
        if self.active_viz:
            return self.active_viz.get_unique_generations()
        return []
    
    def get_statistics(self):
        """Obtiene estadísticas"""
        if self.active_viz:
            return self.active_viz.get_statistics()
        return {}
    
    def change_scale(self, scale_type: str):
        """Cambia la escala"""
        if self.active_viz:
            self.active_viz.change_scale(scale_type)
    
    def toggle_table_selection_mode(self):
        """Alterna modo de selección de tabla"""
        if self.active_viz:
            self.active_viz.toggle_table_selection_mode()
    
    def toggle_hover_enabled(self):
        """Alterna hover"""
        if self.active_viz:
            self.active_viz.toggle_hover_enabled()
    
    def toggle_hide_symbolic(self):
        """Alterna mostrar expresiones simbólicas"""
        if self.active_viz:
            self.active_viz.toggle_hide_symbolic()
    
    def reset_to_defaults(self):
        """Resetea a valores por defecto"""
        if self.active_viz:
            self.active_viz.reset_to_defaults()
    
    # ===== PROPIEDADES DELEGADAS =====
    
    @property
    def plot_initialized(self) -> bool:
        """Retorna si el plot está inicializado"""
        if self.active_viz:
            return self.active_viz.plot_initialized
        return False
    
    @property
    def how_many_generations(self) -> int:
        """Retorna el número de generaciones"""
        if self.active_viz:
            return self.active_viz.how_many_generations
        return 0
    
    @property
    def train_values(self):
        """Retorna valores de training"""
        if self.active_viz:
            return self.active_viz.train_values
        return []
    
    @property
    def colors(self):
        """Retorna colores"""
        if self.active_viz:
            return self.active_viz.colors
        return []
    
    @property
    def config(self):
        """Retorna configuración"""
        if self.active_viz:
            return self.active_viz.config
        return None
    
    def __getattr__(self, name):
        """
        Fallback para cualquier atributo no definido explícitamente
        Lo delega a la visualización activa
        """
        if self.active_viz and hasattr(self.active_viz, name):
            return getattr(self.active_viz, name)
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
    

    def create_convergence_plot(self):
        """
        Crea la gráfica de convergencia del fitness
        
        Returns:
            plotly.graph_objects.Figure o None si no hay datos
        """
        if not self.plot_initialized:
            return None
        
        # Verificar que existan las columnas necesarias
        if 'training' not in self.df_filtered.columns or 'is_best' not in self.df_filtered.columns:
            return None
        
        # Filtrar solo individuos válidos (generaciones >= 0)
        df_valid = self.df_filtered[self.df_filtered['generation'] >= 0].copy()
        
        # Obtener mejores fitness por generación
        best_per_gen = df_valid[df_valid['is_best'] == 1.0].copy()
        
        if len(best_per_gen) == 0:
            # Si no hay columna is_best, calcular el mejor de cada generación
            best_per_gen = df_valid.loc[df_valid.groupby('generation')['training'].idxmin()]
        
        # Ordenar por generación
        best_per_gen = best_per_gen.sort_values('generation')
        
        # Crear figura
        fig = go.Figure()
        
        # Línea de mejor fitness
        fig.add_trace(go.Scatter(
            x=best_per_gen['generation'],
            y=best_per_gen['training'],
            mode='lines+markers',
            name='Best Fitness',
            line=dict(color='#10b981', width=3),
            marker=dict(size=6, color='#10b981'),
            hovertemplate='<b>Generation %{x}</b><br>Fitness: %{y:.4f}<extra></extra>'
        ))
        
        # Opcional: Agregar fitness promedio por generación
        mean_per_gen = df_valid.groupby('generation')['training'].mean().reset_index()
        
        fig.add_trace(go.Scatter(
            x=mean_per_gen['generation'],
            y=mean_per_gen['training'],
            mode='lines',
            name='Mean Fitness',
            line=dict(color='#818cf8', width=2, dash='dash'),
            opacity=0.6,
            hovertemplate='<b>Generation %{x}</b><br>Mean: %{y:.4f}<extra></extra>'
        ))
        
        # Configurar layout
        fig.update_layout(
            title={
                'text': "Fitness Convergence",
                'font': {'size': 16, 'color': 'white'}
            },
            xaxis_title="Generation",
            yaxis_title="Fitness",
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color='white')
            ),
            xaxis=dict(
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            yaxis=dict(
                gridcolor='rgba(255,255,255,0.1)',
                color='white'
            ),
            margin=dict(l=40, r=20, t=60, b=40)
        )
        
        return fig

    def can_show_convergence(self):
        """
        Verifica si se puede mostrar la gráfica de convergencia
        
        Returns:
            bool: True si hay datos suficientes
        """
        if not self.plot_initialized:
            return False
        
        # Verificar que existan las columnas necesarias
        has_training = 'training' in self.df_filtered.columns
        has_generations = 'generation' in self.df_filtered.columns
        
        # Verificar que haya datos válidos
        if has_training and has_generations:
            valid_data = self.df_filtered[
                (self.df_filtered['generation'] >= 0) & 
                (self.df_filtered['training'].notna())
            ]
            return len(valid_data) > 0
        
        return False