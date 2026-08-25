# gemini_client.py
"""
Cliente para la API de Google Gemini.
Maneja llamadas multimodales (texto + imagen) para interpretación de GSGP.
Usa el nuevo SDK google-genai (reemplazo de google-generativeai).
"""

import os
import json
from google import genai
from google.genai import types
from PIL import Image
from io import BytesIO


class GeminiClient:
    """Cliente wrapper para Google Gemini API"""
    
    def __init__(self):
        self.api_key = None
        self.client = None
        self.model_name = 'gemini-2.5-flash'
        self._initialize()
    
    def _initialize(self):
        """Inicializa el cliente con la API key del entorno"""
        self.api_key = os.environ.get('GEMINI_API_KEY')
        
        if not self.api_key or self.api_key == 'your_api_key_here':
            print("⚠️ GEMINI_API_KEY not configured. Set it in .env file.")
            return
        
        try:
            self.client = genai.Client(api_key=self.api_key)
            print("✅ Gemini client initialized successfully")
        except Exception as e:
            print(f"❌ Error initializing Gemini client: {e}")
            self.client = None
    
    def is_available(self):
        """Verifica si el cliente está disponible"""
        return self.client is not None
    
    def interpret(self, metrics_dict, image_bytes=None, language="es"):
        """
        Envía payload multimodal a Gemini para interpretación.
        Incluye reintento automático para rate limits (429).
        
        Args:
            metrics_dict: Dict con métricas del experimento
            image_bytes: Bytes de la imagen de convergencia (PNG)
            language: Idioma de la respuesta ('es' o 'en')
            
        Returns:
            Dict con la interpretación estructurada o error
        """
        if not self.is_available():
            return {
                'success': False,
                'error': 'Gemini API not configured. Please set GEMINI_API_KEY in .env file.'
            }
        
        try:
            # Construir prompt
            prompt = self._build_prompt(metrics_dict, language)
            
            # Construir contenido multimodal
            content_parts = [prompt]
            
            if image_bytes:
                try:
                    image = Image.open(BytesIO(image_bytes))
                    content_parts.append(image)
                    print(f"   ✓ Image attached: {image.size[0]}x{image.size[1]} px")
                except Exception as e:
                    print(f"   ⚠️ Could not attach image: {e}")
            
            # Reintentar con backoff para rate limits
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    wait_time = 30 * (attempt + 1)  # 30s, 60s, 90s
                    if attempt > 0:
                        print(f"   ⏳ Retry {attempt}/{max_retries} - waiting {wait_time}s...")
                        import time
                        time.sleep(wait_time)
                    
                    print(f"   → Sending request to Gemini (attempt {attempt + 1}/{max_retries})...")
                    
                    response = self.client.models.generate_content(
                        model=self.model_name,
                        contents=content_parts,
                        config=types.GenerateContentConfig(
                            temperature=0.3,
                            max_output_tokens=16384,
                            response_mime_type="application/json"
                        )
                    )
                    
                    # Éxito - parsear respuesta
                    response_text = response.text.strip()
                    print(f"   ✓ Response received ({len(response_text)} chars)")
                    
                    try:
                        parsed = json.loads(response_text)
                        return {
                            'success': True,
                            'interpretation': parsed
                        }
                    except json.JSONDecodeError:
                        return {
                            'success': True,
                            'interpretation': {
                                'description': response_text,
                                'diagnosis': '',
                                'visual_evidence': '',
                                'conclusion': '',
                                'recommendations': []
                            }
                        }
                
                except Exception as api_err:
                    error_str = str(api_err)
                    is_rate_limit = '429' in error_str or 'RESOURCE_EXHAUSTED' in error_str
                    
                    if is_rate_limit and attempt < max_retries - 1:
                        print(f"   ⚠️ Rate limit hit (attempt {attempt + 1}), will retry...")
                        continue
                    elif is_rate_limit:
                        print(f"   ❌ Rate limit persists after {max_retries} attempts")
                        return {
                            'success': False,
                            'error': 'Gemini API rate limit exceeded. Please wait 1-2 minutes and try again. If using free tier, daily limits may apply.'
                        }
                    else:
                        raise api_err
                
        except Exception as e:
            print(f"   ❌ Gemini API error: {e}")
            import traceback
            traceback.print_exc()
            
            # Mensaje limpio para el usuario
            error_str = str(e)
            if 'API_KEY' in error_str or 'authentication' in error_str.lower():
                clean_msg = 'Invalid Gemini API key. Please check your .env file.'
            elif 'quota' in error_str.lower() or '429' in error_str:
                clean_msg = 'Gemini API rate limit exceeded. Please wait 1-2 minutes and try again.'
            else:
                clean_msg = f'Gemini API error. Please try again later.'
            
            return {
                'success': False,
                'error': clean_msg
            }
    
    def _build_prompt(self, metrics_dict, language="es"):
        """
        Construye el prompt estructurado y detallado para Gemini.
        
        Args:
            metrics_dict: Dict con metrics y summary
            language: Idioma de respuesta
        """
        metrics = metrics_dict.get('metrics', {})
        summary = metrics_dict.get('summary', {})
        
        # Construir tabla completa de métricas
        table_rows = []
        generations = metrics.get('generation', [])
        rmse_best = metrics.get('rmse_best', [])
        rmse_mean = metrics.get('rmse_mean', [])
        diversity = metrics.get('diversity', [])
        centroid_shift = metrics.get('centroid_shift', [])
        
        # Incluir TODAS las generaciones para que Gemini pueda analizar transiciones
        for i in range(len(generations)):
            row = f"| {int(generations[i])} | {rmse_best[i]:.6f} | {rmse_mean[i]:.6f} | {diversity[i]:.6f} | {centroid_shift[i]:.6f} |"
            table_rows.append(row)
        
        table_str = "\n".join(table_rows)
        
        # ===== Calcular análisis previos para dar contexto a Gemini =====
        analysis_highlights = self._compute_analysis_highlights(
            generations, rmse_best, rmse_mean, diversity, centroid_shift
        )
        
        # Métricas resumen completas
        summary_text = ""
        if summary.get('convergence'):
            conv = summary['convergence']
            summary_text += f"\n  - Mejor generación (menor error): {conv.get('best_generation', 'N/A')}"
            summary_text += f"\n  - Generaciones de estancamiento (sin mejora desde la mejor): {conv.get('generations_no_improvement', 'N/A')}"
            summary_text += f"\n  - Tasa de convergencia (mejora relativa inicio→fin): {conv.get('convergence_rate', 'N/A')}"
        
        if summary.get('generalization'):
            gen = summary['generalization']
            summary_text += f"\n  - Mejor fitness de entrenamiento: {gen.get('best_train_fitness', 'N/A')}"
            summary_text += f"\n  - Mejor fitness de prueba: {gen.get('best_test_fitness', 'N/A')}"
            summary_text += f"\n  - Gap de generalización: {gen.get('generalization_gap', 'N/A')}"
            summary_text += f"\n  - Overfitting detectado: {'Sí' if gen.get('overfitting_detected') else 'No'}"
        
        if summary.get('complexity'):
            comp = summary['complexity']
            summary_text += f"\n  - Tamaño mínimo de modelo: {comp.get('min_size', 'N/A')}"
            summary_text += f"\n  - Tamaño máximo de modelo: {comp.get('max_size', 'N/A')}"
            summary_text += f"\n  - Tamaño medio de modelos: {comp.get('mean_size', 'N/A')}"
            summary_text += f"\n  - Tamaño del mejor modelo: {comp.get('best_model_size', 'N/A')}"
            if comp.get('size_fitness_correlation') is not None:
                summary_text += f"\n  - Correlación tamaño-fitness: {comp.get('size_fitness_correlation', 'N/A')}"
        
        lang_instruction = "Responde completamente en español." if language == "es" else "Respond entirely in English."
        
        total_gens = int(generations[-1]) if generations else 0
        num_datapoints = len(generations)
        
        prompt = f"""Eres un experto en algoritmos evolutivos y programación genética. Vas a analizar una ejecución de un algoritmo de Programación Genética Semántica Geométrica (GSGP).

## Contexto para tu análisis
GSGP es un algoritmo evolutivo que busca la mejor solución matemática (modelo) para un problema de regresión. Funciona así:
- Comienza con una población de soluciones aleatorias (generación 0).
- En cada generación, crea nuevas soluciones combinando geométricamente las existentes en el espacio semántico.
- El RMSE (Root Mean Squared Error) mide qué tan buena es cada solución — menor RMSE = mejor solución.
- La diversidad mide qué tan diferentes son las soluciones entre sí — más diversidad = mayor exploración.
- El desplazamiento del centroide indica cuánto se mueve el "centro" de la población — movimiento alto = búsqueda activa.

## Datos del experimento
- Total de generaciones evaluadas: {total_gens}
- Puntos de datos: {num_datapoints}

### Métricas resumen:{summary_text}

### Análisis preliminar del sistema:{analysis_highlights}

### Datos completos por generación:
| Generación | RMSE_best | RMSE_mean | Diversidad | Centroid_shift |
|------------|-----------|-----------|------------|----------------|
{table_str}

### Gráfica de convergencia:
(Se adjunta la imagen de la curva de convergencia — analízala visualmente)

## Tu tarea
Genera un reporte DETALLADO y PEDAGÓGICO que cualquier persona pueda entender, no solo un experto. Explica los conceptos cuando los uses. El reporte debe cubrir:

1. **Resumen ejecutivo**: Describe en 3-4 oraciones qué pasó en este experimento. ¿El algoritmo encontró una buena solución? ¿Fue eficiente?

2. **Análisis fase por fase**: Divide la evolución en fases claras (ej: exploración inicial, mejora rápida, estancamiento, refinamiento final). Para CADA fase indica:
   - Qué generaciones abarca
   - Qué pasó con el error (RMSE)
   - Qué pasó con la diversidad y el movimiento del centroide
   - Por qué ocurrió esto (interpretación)

3. **Análisis de la mejor generación**: Explica en detalle:
   - En qué generación se encontró la mejor solución y por qué probablemente ahí
   - Qué estaba pasando con la población en ese momento (diversidad, centroide)
   - Cuántas generaciones pasaron después sin mejorar (estancamiento) y qué significa esto

4. **Trayectoria del mejor individuo**: Traza cómo evolucionó el mejor modelo a lo largo del tiempo:
   - ¿Cómo cambió el RMSE_best generación a generación? ¿Hubo mejoras graduales o saltos grandes?
   - Identifica los momentos clave donde ocurrieron las mejoras más significativas
   - ¿En qué punto dejó de mejorar? ¿Fue abrupto o gradual?
   - Describe el "recorrido" completo: desde la primera generación hasta la última, como una narrativa

5. **Análisis de cambios en el espacio semántico**: Interpreta qué significan los datos de diversidad y centroide en términos del espacio semántico de las soluciones:
   - ¿Las soluciones se están concentrando en una región del espacio o se mantienen dispersas?
   - ¿El centroide se movió hacia una dirección específica o se quedó estático? ¿Qué implica para la búsqueda?
   - ¿Las soluciones se están haciendo más similares entre sí (homogeneización) o mantienen variedad?
   - Explica en términos intuitivos: si imaginamos las soluciones como puntos en un mapa, ¿qué está pasando con esos puntos a lo largo de las generaciones?

6. **Análisis de diversidad y exploración**: Responde detalladamente:
   - ¿La población mantuvo diversidad suficiente o colapsó?
   - ¿Hubo convergencia prematura (pérdida de diversidad antes de encontrar buena solución)?
   - ¿El centroide dejó de moverse? ¿Cuándo y por qué?

7. **Análisis de la brecha entre generaciones**: Explica en detalle:
   - ¿La diferencia entre el mejor individuo (RMSE_best) y el promedio (RMSE_mean) es grande o pequeña?
   - ¿Esta brecha creció o se redujo con las generaciones? ¿Qué implica?

8. **Evaluación de generalización y overfitting**: Si hay datos de train/test:
   - ¿El modelo generaliza bien o solo memoriza los datos de entrenamiento?
   - ¿Hay señales de overfitting?

9. **Análisis visual de la gráfica**: Describe qué ves en la imagen:
   - Forma general de la curva (exponencial, logarítmica, escalonada, etc.)
   - Puntos de inflexión visibles
   - Zonas de meseta o estancamiento
   - Ruido u oscilaciones
   - Diferencia visual entre la curva del mejor y la curva promedio

10. **Conclusión**: Clasifica el tipo de convergencia y da un veredicto general:
   - Tipo: rápida, gradual, prematura, estable, oscilante, estancada
   - ¿Se aprovechó bien el presupuesto computacional (número de generaciones)?
   - ¿El resultado final es satisfactorio?

11. **Recomendaciones**: Lista 3-5 recomendaciones concretas y específicas para mejorar esta ejecución. Para CADA una explica:
   - Qué cambiar (parámetro, estrategia, etc.)
   - Por qué (basado en lo observado en los datos)
   - Qué efecto esperado tendría

12. **Métricas clave**: Resume las métricas más importantes en formato conciso.

{lang_instruction}

Responde ESTRICTAMENTE en formato JSON con los siguientes campos:
{{
    "executive_summary": "Resumen ejecutivo de 3-4 oraciones",
    "phase_analysis": "Análisis detallado fase por fase de la evolución",
    "best_generation_analysis": "Análisis detallado de la mejor generación y su contexto",
    "best_trajectory": "Trayectoria completa del mejor individuo generación a generación",
    "semantic_space_analysis": "Interpretación de los cambios en el espacio semántico de las soluciones",
    "diversity_analysis": "Análisis de diversidad, exploración y convergencia de la población",
    "generational_gap_analysis": "Análisis de la brecha entre mejor individuo y promedio",
    "generalization_analysis": "Evaluación de generalización y overfitting",
    "visual_evidence": "Descripción detallada de lo observado en la gráfica de convergencia",
    "conclusion": "Conclusión con clasificación del tipo de convergencia y veredicto",
    "recommendations": ["Recomendación 1 con explicación completa", "Recomendación 2...", "..."],
    "key_metrics": "Resumen conciso de las métricas más importantes"
}}"""
        
        return prompt
    
    def _compute_analysis_highlights(self, generations, rmse_best, rmse_mean, diversity, centroid_shift):
        """
        Calcula análisis previos para dar mayor contexto a Gemini.
        """
        if not generations or len(generations) == 0:
            return "\n  (Sin datos suficientes)"
        
        highlights = ""
        
        try:
            import numpy as np
            best_arr = np.array(rmse_best)
            mean_arr = np.array(rmse_mean)
            div_arr = np.array(diversity)
            cent_arr = np.array(centroid_shift)
            gen_arr = np.array(generations)
            
            # Mejor generación
            best_idx = np.argmin(best_arr)
            highlights += f"\n  - Mejor RMSE alcanzado: {best_arr[best_idx]:.6f} en generación {int(gen_arr[best_idx])}"
            highlights += f"\n  - RMSE inicial (gen {int(gen_arr[0])}): {best_arr[0]:.6f}"
            highlights += f"\n  - RMSE final (gen {int(gen_arr[-1])}): {best_arr[-1]:.6f}"
            
            # Mejora total
            if best_arr[0] > 0:
                mejora_pct = ((best_arr[0] - best_arr[best_idx]) / best_arr[0]) * 100
                highlights += f"\n  - Mejora total del RMSE: {mejora_pct:.1f}%"
            
            # Brecha best vs mean
            gap_initial = mean_arr[0] - best_arr[0]
            gap_final = mean_arr[-1] - best_arr[-1]
            highlights += f"\n  - Brecha best-mean inicial: {gap_initial:.6f}"
            highlights += f"\n  - Brecha best-mean final: {gap_final:.6f}"
            if gap_initial > 0:
                gap_change = ((gap_final - gap_initial) / gap_initial) * 100
                highlights += f"\n  - Cambio en la brecha: {gap_change:+.1f}%"
            
            # Diversidad
            highlights += f"\n  - Diversidad inicial: {div_arr[0]:.4f}"
            highlights += f"\n  - Diversidad final: {div_arr[-1]:.4f}"
            highlights += f"\n  - Diversidad máxima: {div_arr.max():.4f} en gen {int(gen_arr[np.argmax(div_arr)])}"
            highlights += f"\n  - Diversidad mínima: {div_arr.min():.4f} en gen {int(gen_arr[np.argmin(div_arr)])}"
            
            # Centroide
            highlights += f"\n  - Mayor movimiento del centroide: {cent_arr.max():.4f} en gen {int(gen_arr[np.argmax(cent_arr)])}"
            if len(cent_arr) > 3:
                moving_avg = np.convolve(cent_arr, np.ones(3)/3, mode='valid')
                slowdown_idx = np.argmin(moving_avg)
                highlights += f"\n  - Centroide más estable alrededor de gen {int(gen_arr[slowdown_idx + 1])}"
            
            # Detectar fases de mejora
            improvements = []
            for i in range(1, len(best_arr)):
                if best_arr[i] < best_arr[i-1]:
                    improvement = best_arr[i-1] - best_arr[i]
                    improvements.append((int(gen_arr[i]), improvement))
            
            if improvements:
                biggest_jump = max(improvements, key=lambda x: x[1])
                highlights += f"\n  - Mayor mejora en una sola transición: gen {biggest_jump[0]} (RMSE bajó {biggest_jump[1]:.6f})"
                highlights += f"\n  - Total de generaciones con mejora: {len(improvements)} de {len(best_arr)-1}"
            
        except Exception as e:
            highlights += f"\n  (Error calculando análisis: {e})"
        
        return highlights


# Instancia global
gemini_client = GeminiClient()
