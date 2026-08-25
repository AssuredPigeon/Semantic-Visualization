# interpretation.py
"""
Módulo principal de interpretación para GSGP Visualization.
Orquesta: recolección de métricas → generación de imagen → llamada a Gemini → generación de PDF.
"""

import os
import json
import base64
from datetime import datetime
from io import BytesIO

import numpy as np
import plotly.graph_objects as go
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

from gemini_client import gemini_client
from statistics_module import GSGPStatistics


# Directorio para guardar historial
INTERPRETATIONS_DIR = os.path.join(os.path.dirname(__file__), 'interpretations')


def ensure_interpretations_dir():
    """Crea el directorio de interpretaciones si no existe"""
    os.makedirs(INTERPRETATIONS_DIR, exist_ok=True)


def collect_metrics(processor):
    """
    Recolecta todas las métricas del procesador actual.
    
    Args:
        processor: Instancia de EnhancedDataProcessor con datos cargados
        
    Returns:
        Dict con métricas o None
    """
    if not processor.is_loaded:
        return None
    
    try:
        stats = processor.get_statistics()
        if not stats or not stats.get('success'):
            # Intentar directamente con el módulo de estadísticas
            from statistics_module import GSGPStatistics
            stats_module = GSGPStatistics(processor.viz_auto)
            full_metrics = stats_module.get_full_metrics_for_interpretation()
            return full_metrics
        
        # Si get_statistics funcionó, construir métricas desde ahí
        from statistics_module import GSGPStatistics
        stats_module = GSGPStatistics(processor.viz_auto)
        full_metrics = stats_module.get_full_metrics_for_interpretation()
        return full_metrics
        
    except Exception as e:
        print(f"❌ Error collecting metrics: {e}")
        import traceback
        traceback.print_exc()
        return None


def generate_convergence_image(processor, width=768, height=512):
    """
    Genera imagen PNG de la gráfica de convergencia usando Plotly + kaleido.
    
    Args:
        processor: Instancia de EnhancedDataProcessor
        width: Ancho de la imagen
        height: Alto de la imagen
        
    Returns:
        Bytes de la imagen PNG o None
    """
    try:
        stats_module = GSGPStatistics(processor.viz_auto)
        
        fig = stats_module.create_convergence_chart()
        if fig is None:
            print("⚠️ Could not create convergence chart")
            return None
        
        # Ajustar layout para exportación
        fig.update_layout(
            width=width,
            height=height,
            font=dict(size=14),
            title=dict(font=dict(size=18))
        )
        
        # Exportar como PNG usando kaleido
        img_bytes = fig.to_image(format="png", width=width, height=height, engine="kaleido")
        
        print(f"✓ Convergence image generated: {len(img_bytes)} bytes ({width}x{height})")
        return img_bytes
        
    except Exception as e:
        print(f"❌ Error generating convergence image: {e}")
        import traceback
        traceback.print_exc()
        return None


def _flatten_content(content, depth=0):
    """
    Convierte contenido (str, dict, list) en texto legible para el PDF.
    Gemini a veces devuelve dicts anidados en vez de texto plano.
    """
    if isinstance(content, str):
        # Intentar parsear strings que parecen JSON
        stripped = content.strip()
        if (stripped.startswith('{') and stripped.endswith('}')) or \
           (stripped.startswith('[') and stripped.endswith(']')):
            try:
                import json
                parsed = json.loads(stripped)
                return _flatten_content(parsed, depth)
            except (json.JSONDecodeError, ValueError):
                # Intentar limpiar valores no-JSON como "1.0 (gen 60)"
                import re
                cleaned = re.sub(r':\s*([\d.]+)\s*\(([^)]+)\)', r': "\1 (\2)"', stripped)
                try:
                    parsed = json.loads(cleaned)
                    return _flatten_content(parsed, depth)
                except (json.JSONDecodeError, ValueError):
                    pass
        return content
    
    if isinstance(content, dict):
        parts = []
        for key, value in content.items():
            # Convertir snake_case a título legible
            key_str = _humanize_key(str(key).strip())
            
            if isinstance(value, dict):
                # Sub-sección con múltiples campos
                parts.append(f"<b>{key_str}</b>")
                for sub_key, sub_val in value.items():
                    sub_key_clean = _humanize_key(str(sub_key).strip())
                    if isinstance(sub_val, (dict, list)):
                        parts.append(f"  • <b>{sub_key_clean}:</b> {_flatten_content(sub_val, depth+1)}")
                    else:
                        parts.append(f"  • <b>{sub_key_clean}:</b> {sub_val}")
                parts.append("")  # Línea en blanco entre sub-secciones
            elif isinstance(value, list):
                parts.append(f"<b>{key_str}:</b>")
                for item in value:
                    parts.append(f"  • {item}")
            else:
                parts.append(f"<b>{key_str}:</b> {value}")
        
        return "\n".join(parts)
    
    if isinstance(content, list):
        return "\n".join(f"• {item}" for item in content)
    
    return str(content)


def _humanize_key(key):
    """
    Convierte keys tipo snake_case o camelCase a títulos legibles.
    Ej: 'phase_1_exploracion_inicial' → 'Fase 1: Exploración inicial'
        'generation_found' → 'Generación encontrada'
        'best_training_fitness' → 'Mejor training fitness'
    """
    import re
    
    # Si ya es legible (tiene espacios y empieza con mayúscula), no tocar
    if ' ' in key and key[0].isupper() and '_' not in key:
        return key
    
    # Reemplazar guiones bajos por espacios
    result = key.replace('_', ' ')
    
    # Agregar espacio antes de mayúsculas (camelCase)
    result = re.sub(r'([a-z])([A-Z])', r'\1 \2', result)
    
    # Capitalizar primera letra de cada oración
    result = result.strip().capitalize()
    
    # Detectar patrón "Fase N ..." y agregar ":"
    result = re.sub(r'^(Fase \d+)\s+', r'\1: ', result, flags=re.IGNORECASE)
    result = re.sub(r'^(Phase \d+)\s+', r'\1: ', result, flags=re.IGNORECASE)
    
    return result


def _clean_inline_labels(text):
    """
    Limpia labels inline que Gemini pone dentro de strings.
    Convierte 'generation_found: texto' → '<b>Generation found:</b> texto'
    También convierte **markdown bold** → <b>HTML bold</b>
    """
    import re
    
    # Convertir markdown bold **texto** a HTML bold <b>texto</b>
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    
    # Limpiar cualquier ** suelto que haya quedado huérfano
    text = text.replace('**', '')
    
    # Convertir labels tipo snake_case al inicio de línea/párrafo a bold legible
    # Patrón: word_word_word: (al inicio de línea)
    def replace_label(match):
        label = match.group(1)
        # Convertir snake_case a título legible
        readable = label.replace('_', ' ').strip().capitalize()
        return f"<b>{readable}:</b>"
    
    # Labels al inicio de texto o después de salto de línea
    text = re.sub(r'(?:^|\n)([a-z][a-z_]+):\s', lambda m: (('\n' if m.group(0).startswith('\n') else '') + replace_label(m) + ' '), text)
    
    return text


def generate_pdf_report(metadata, metrics_data, llm_response, chart_image_bytes=None, lang='en'):
    """
    Genera un PDF estructurado con el reporte de interpretación.
    
    Args:
        metadata: Dict con run_id, algorithm, dataset, date
        metrics_data: Dict con metrics y summary
        llm_response: Dict con interpretation (description, diagnosis, etc.)
        chart_image_bytes: Bytes de la imagen de convergencia
        
    Returns:
        Bytes del PDF generado
    """
    buffer = BytesIO()
    
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50
    )
    
    # Estilos
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=22,
        textColor=colors.HexColor('#1a1a2e'),
        spaceAfter=20,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#16213e'),
        spaceAfter=10,
        spaceBefore=15,
        borderWidth=0,
        borderColor=colors.HexColor('#4361ee'),
        borderPadding=5,
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#333333'),
        alignment=TA_JUSTIFY,
        spaceAfter=8
    )
    
    meta_style = ParagraphStyle(
        'MetaStyle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#666666'),
        alignment=TA_CENTER,
        spaceAfter=5
    )
    
    # Construir el documento
    story = []
    
    # ===== TÍTULO =====
    story.append(Paragraph("GSGP Interpretation Report", title_style))
    _subtitle = "AI Interpretation Report" if lang == 'en' else "Reporte de Interpretación con IA"
    story.append(Paragraph(_subtitle, meta_style))
    
    # ===== METADATA =====
    date_str = metadata.get('date', datetime.now().strftime('%Y-%m-%d %H:%M'))
    meta_text = f"Run: {metadata.get('run_id', 'N/A')} | Algorithm: {metadata.get('algorithm', 'GSGP')} | Dataset: {metadata.get('dataset', 'N/A')} | Date: {date_str}"
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#4361ee')))
    story.append(Spacer(1, 15))
    
    # ===== GRÁFICA DE CONVERGENCIA =====
    if chart_image_bytes:
        _conv_title = "Convergence Chart" if lang == 'en' else "Gráfica de Convergencia"
        story.append(Paragraph(_conv_title, heading_style))
        try:
            img_buffer = BytesIO(chart_image_bytes)
            img = RLImage(img_buffer, width=5.5*inch, height=3.5*inch)
            story.append(img)
            story.append(Spacer(1, 10))
        except Exception as e:
            story.append(Paragraph(f"(Error al insertar imagen: {e})", body_style))
    
    # ===== TABLA DE MÉTRICAS =====
    metrics = metrics_data.get('metrics', {})
    if metrics and metrics.get('generation'):
        _metrics_title = "Metrics by Generation" if lang == 'en' else "Métricas por Generación"
        story.append(Paragraph(_metrics_title, heading_style))
        
        # Header
        diversity_label = 'Diversity' if lang == 'en' else 'Diversidad'
        table_data = [['Gen', 'RMSE Best', 'RMSE Mean', diversity_label, 'Centroid Shift']]
        
        generations = metrics['generation']
        rmse_best = metrics.get('rmse_best', [])
        rmse_mean = metrics.get('rmse_mean', [])
        diversity = metrics.get('diversity', [])
        centroid_shift = metrics.get('centroid_shift', [])
        
        # Limitar filas para que quepa en el PDF
        step = max(1, len(generations) // 20)
        
        for i in range(0, len(generations), step):
            row = [
                str(int(generations[i])),
                f"{rmse_best[i]:.4f}" if i < len(rmse_best) else '-',
                f"{rmse_mean[i]:.4f}" if i < len(rmse_mean) else '-',
                f"{diversity[i]:.4f}" if i < len(diversity) else '-',
                f"{centroid_shift[i]:.4f}" if i < len(centroid_shift) else '-'
            ]
            table_data.append(row)
        
        # Última generación
        if len(generations) > 0 and (len(generations) - 1) % step != 0:
            i = len(generations) - 1
            row = [
                str(int(generations[i])),
                f"{rmse_best[i]:.4f}" if i < len(rmse_best) else '-',
                f"{rmse_mean[i]:.4f}" if i < len(rmse_mean) else '-',
                f"{diversity[i]:.4f}" if i < len(diversity) else '-',
                f"{centroid_shift[i]:.4f}" if i < len(centroid_shift) else '-'
            ]
            table_data.append(row)
        
        table = Table(table_data, colWidths=[50, 90, 90, 90, 90])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4361ee')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4ff')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(table)
        story.append(Spacer(1, 15))
    
    # ===== MÉTRICAS RESUMEN =====
    summary = metrics_data.get('summary', {})
    if any(summary.values()):
        _summary_title = "Summary Metrics" if lang == 'en' else "Métricas Resumen"
        story.append(Paragraph(_summary_title, heading_style))
        
        summary_lines = []

        if summary.get('convergence'):
            conv = summary['convergence']
            if lang == 'en':
                summary_lines.append(f"<b>Convergence:</b> Best at generation {conv.get('best_generation', 'N/A')}, "
                                    f"convergence rate: {conv.get('convergence_rate', 0):.2%}, "
                                    f"generations without improvement: {conv.get('generations_no_improvement', 'N/A')}")
            else:
                summary_lines.append(f"<b>Convergencia:</b> Mejor en generación {conv.get('best_generation', 'N/A')}, "
                                    f"tasa de convergencia: {conv.get('convergence_rate', 0):.2%}, "
                                    f"generaciones sin mejora: {conv.get('generations_no_improvement', 'N/A')}")
                

        if summary.get('generalization'):
            gen = summary['generalization']
            if lang == 'en':
                summary_lines.append(f"<b>Generalization:</b> Gap: {gen.get('generalization_gap', 0):.4f}, "
                                    f"Overfitting: {'Yes' if gen.get('overfitting_detected') else 'No'}")
            else:
                summary_lines.append(f"<b>Generalización:</b> Gap: {gen.get('generalization_gap', 0):.4f}, "
                                    f"Overfitting: {'Sí' if gen.get('overfitting_detected') else 'No'}")

        if summary.get('complexity'):
            comp = summary['complexity']
            if lang == 'en':
                summary_lines.append(f"<b>Complexity:</b> Mean size: {comp.get('mean_size', 'N/A'):.1f}, "
                                    f"Size-fitness correlation: {comp.get('size_fitness_correlation', 'N/A')}")
            else:
                summary_lines.append(f"<b>Complejidad:</b> Tamaño medio: {comp.get('mean_size', 'N/A'):.1f}, "
                                    f"Correlación tamaño-fitness: {comp.get('size_fitness_correlation', 'N/A')}")
        
        for line in summary_lines:
            story.append(Paragraph(line, body_style))
        
        story.append(Spacer(1, 10))
    
    # ===== INTERPRETACIÓN LLM =====
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#4361ee')))
    story.append(Spacer(1, 10))
    _ai_title = "AI Interpretation (Gemini)" if lang == 'en' else "Interpretación con IA (Gemini)"
    story.append(Paragraph(_ai_title, title_style))
    story.append(Spacer(1, 10))
    
    interpretation = llm_response.get('interpretation', {})

    if lang == 'en':
        sections = [
            ('Executive Summary',
            interpretation.get('executive_summary', interpretation.get('description', 'Not available'))),
            ('Phase-by-Phase Analysis',
            interpretation.get('phase_analysis', '')),
            ('Best Generation Analysis',
            interpretation.get('best_generation_analysis', '')),
            ('Best Individual Trajectory',
            interpretation.get('best_trajectory', '')),
            ('Semantic Space Changes',
            interpretation.get('semantic_space_analysis', '')),
            ('Diversity and Exploration Analysis',
            interpretation.get('diversity_analysis', '')),
            ('Gap Between Best Individual and Average',
            interpretation.get('generational_gap_analysis', '')),
            ('Generalization Evaluation',
            interpretation.get('generalization_analysis', interpretation.get('diagnosis', ''))),
            ('Visual Evidence from Chart',
            interpretation.get('visual_evidence', 'Not available')),
            ('Conclusion',
            interpretation.get('conclusion', 'Not available')),
            ('Key Metrics',
            interpretation.get('key_metrics', '')),
        ]
    else:
        sections = [
            ('Resumen Ejecutivo',
            interpretation.get('executive_summary', interpretation.get('description', 'No disponible'))),
            ('Análisis Fase por Fase',
            interpretation.get('phase_analysis', '')),
            ('Análisis de la Mejor Generación',
            interpretation.get('best_generation_analysis', '')),
            ('Trayectoria del Mejor Individuo',
            interpretation.get('best_trajectory', '')),
            ('Cambios en el Espacio Semántico',
            interpretation.get('semantic_space_analysis', '')),
            ('Análisis de Diversidad y Exploración',
            interpretation.get('diversity_analysis', '')),
            ('Brecha entre Mejor Individuo y Promedio',
            interpretation.get('generational_gap_analysis', '')),
            ('Evaluación de Generalización',
            interpretation.get('generalization_analysis', interpretation.get('diagnosis', ''))),
            ('Evidencias Visuales de la Gráfica',
            interpretation.get('visual_evidence', 'No disponible')),
            ('Conclusión',
            interpretation.get('conclusion', 'No disponible')),
            ('Métricas Clave',
            interpretation.get('key_metrics', '')),
        ]
    
    for title, content in sections:
        if content and str(content).strip():
            story.append(Paragraph(title, heading_style))
            # Convertir contenido a texto legible si es dict/list
            content_str = _flatten_content(content)
            # Limpiar labels inline tipo "generation_found:" → bold
            content_str = _clean_inline_labels(content_str)
            paragraphs = content_str.split('\n')
            for para in paragraphs:
                para = para.strip()
                if para:
                    story.append(Paragraph(para, body_style))
            story.append(Spacer(1, 5))
    
    # Recomendaciones
    recommendations = interpretation.get('recommendations', [])
    if recommendations:
        _rec_title = "Recommendations" if lang == 'en' else "Recomendaciones"
        story.append(Paragraph(_rec_title, heading_style))
        import re
        for i, rec in enumerate(recommendations, 1):
            rec_str = str(rec).strip()
            # Limpiar numeración duplicada: "**1. texto" o "1. **1. texto" etc.
            rec_str = re.sub(r'^[\*]*\s*\d+[\.\)]\s*[\*]*\s*', '', rec_str)
            # Convertir markdown bold **texto** a HTML bold <b>texto</b>
            rec_str = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', rec_str)
            # Limpiar labels inline
            rec_str = _clean_inline_labels(rec_str)
            story.append(Paragraph(f"<b>{i}.</b> {rec_str}", body_style))
            story.append(Spacer(1, 3))
    
    # ===== FOOTER =====
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    footer_style = ParagraphStyle('FooterStyle', parent=styles['Normal'], 
                                  fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    story.append(Paragraph(
        f"Generated by GSGP Visualization Tool | Powered by Google Gemini | {date_str}",
        footer_style
    ))
    
    # Construir PDF
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    print(f"✓ PDF report generated: {len(pdf_bytes)} bytes")
    return pdf_bytes


def save_interpretation_history(run_id, metrics_data, llm_response):
    """
    Guarda el historial de interpretación como archivo JSON.
    
    Args:
        run_id: Identificador del experimento
        metrics_data: Datos de métricas enviados
        llm_response: Respuesta del LLM
    """
    try:
        ensure_interpretations_dir()
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{run_id}.json"
        filepath = os.path.join(INTERPRETATIONS_DIR, filename)
        
        record = {
            'timestamp': datetime.now().isoformat(),
            'run_id': run_id,
            'metrics': metrics_data,
            'llm_response': llm_response
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(record, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"✓ Interpretation saved: {filename}")
        return filepath
        
    except Exception as e:
        print(f"❌ Error saving interpretation: {e}")
        return None


def get_interpretation_history():
    """
    Retorna lista de interpretaciones guardadas.
    
    Returns:
        Lista de dicts con metadata de cada interpretación
    """
    ensure_interpretations_dir()
    
    history = []
    
    try:
        for filename in sorted(os.listdir(INTERPRETATIONS_DIR), reverse=True):
            if filename.endswith('.json'):
                filepath = os.path.join(INTERPRETATIONS_DIR, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        record = json.load(f)
                    
                    history.append({
                        'filename': filename,
                        'timestamp': record.get('timestamp', ''),
                        'run_id': record.get('run_id', ''),
                        'has_response': bool(record.get('llm_response'))
                    })
                except:
                    continue
    except Exception as e:
        print(f"❌ Error reading history: {e}")
    
    return history


def run_full_interpretation(processor, metadata=None, lang='en'):
    """
    Ejecuta el pipeline completo de interpretación.
    
    Args:
        processor: Instancia de EnhancedDataProcessor con datos cargados
        metadata: Dict con run_id, algorithm, dataset (opcional)
        
    Returns:
        Dict con success, pdf_bytes, interpretation, o error
    """
    if not processor.is_loaded:
        return {'success': False, 'error': 'No data loaded. Please upload a CSV first.'}
    
    # Metadata por defecto
    if metadata is None:
        metadata = {}
    
    metadata.setdefault('run_id', f"gsgp_{datetime.now().strftime('%H%M%S')}")
    metadata.setdefault('algorithm', 'GSGP')
    metadata.setdefault('dataset', 'Unknown')
    metadata.setdefault('date', datetime.now().strftime('%Y-%m-%d %H:%M'))
    
    print(f"\n{'='*60}")
    print(f"🤖 STARTING AI INTERPRETATION PIPELINE")
    print(f"   Run ID: {metadata['run_id']}")
    print(f"{'='*60}")
    
    # 1. Recolectar métricas
    print("\n📊 Step 1: Collecting metrics...")
    metrics_data = collect_metrics(processor)
    if not metrics_data:
        return {'success': False, 'error': 'Could not collect metrics. Make sure data is loaded and has training values.'}
    
    print(f"   ✓ Metrics collected: {len(metrics_data.get('metrics', {}).get('generation', []))} generations")
    
    # 2. Generar imagen de convergencia
    print("\n📈 Step 2: Generating convergence chart...")
    chart_image_bytes = generate_convergence_image(processor)
    if chart_image_bytes:
        print(f"   ✓ Chart image: {len(chart_image_bytes)} bytes")
    else:
        print("   ⚠️ Could not generate chart image, continuing without it")
    
    # 3. Llamar a Gemini
    print("\n🤖 Step 3: Calling Gemini API...")
    llm_response = gemini_client.interpret(
        metrics_dict=metrics_data,
        image_bytes=chart_image_bytes,
        language=lang
    )
    
    if not llm_response.get('success'):
        error_msg = llm_response.get('error', 'Unknown error from Gemini')
        print(f"   ❌ Gemini error: {error_msg}")
        return {'success': False, 'error': error_msg}
    
    print("   ✓ Gemini response received")
    
    # 4. Guardar historial
    print("\n💾 Step 4: Saving interpretation history...")
    save_interpretation_history(metadata['run_id'], metrics_data, llm_response)
    
    # 5. Generar PDF
    print("\n📄 Step 5: Generating PDF report...")
    pdf_bytes = generate_pdf_report(metadata, metrics_data, llm_response, chart_image_bytes, lang=lang)
    
    if not pdf_bytes:
        return {'success': False, 'error': 'Could not generate PDF report'}
    
    print(f"\n{'='*60}")
    print(f"✅ INTERPRETATION PIPELINE COMPLETE")
    print(f"   PDF size: {len(pdf_bytes)} bytes")
    print(f"{'='*60}\n")
    
    return {
        'success': True,
        'pdf_bytes': pdf_bytes,
        'interpretation': llm_response.get('interpretation', {}),
        'run_id': metadata['run_id']
    }
