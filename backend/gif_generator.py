# gif_generator.py
"""
Server-side GIF generation for GSGP Visualization.
Uses matplotlib + Pillow to generate animated GIFs from visualization data.
Downloads feel instant because the server does all the rendering.
"""

import io
import re
import colorsys
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image
from matplotlib.colors import to_hex



# ========== COLOR CONVERSION ==========

def hsl_to_hex(hsl_string):
    """
    Convert CSS hsl() color string to hex color.
    Example: 'hsl(65.75, 100%, 50.0%)' -> '#e0ff00'
    Also handles hex colors, rgb(), and named colors (passthrough).
    """
    if not isinstance(hsl_string, str):
        return '#888888'
    
    hsl_string = hsl_string.strip()
    
    # Already hex
    if hsl_string.startswith('#'):
        return hsl_string
    
    # Handle rgb()
    rgb_match = re.match(r'rgb\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)', hsl_string)
    if rgb_match:
        r, g, b = [int(float(x)) for x in rgb_match.groups()]
        return f'#{r:02x}{g:02x}{b:02x}'
    
    # Handle hsl()
    hsl_match = re.match(r'hsl\(\s*([\d.]+)\s*,\s*([\d.]+)%?\s*,\s*([\d.]+)%?\s*\)', hsl_string)
    if hsl_match:
        h = float(hsl_match.group(1)) / 360.0
        s = float(hsl_match.group(2)) / 100.0
        l = float(hsl_match.group(3)) / 100.0
        r, g, b = colorsys.hls_to_rgb(h, l, s)  # colorsys uses HLS order
        return f'#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}'
    
    # Fallback
    try:
        return to_hex(hsl_string)
    except:
        return '#888888'


def convert_color(color):
    """Convert any CSS color to matplotlib-compatible hex."""
    return hsl_to_hex(color)


# ========== GIF GENERATION ==========

def generate_scatter_gif(processor, rotation=False, show_evolution=False, force_mode=None, use_gen_as_z=False, lang='en'):
    """
    Generate an animated GIF of the scatter plot.
    
    Args:
        processor: The data processor with loaded visualization data
        rotation: If True, generate a 3D rotation GIF
        show_evolution: If True, include the best evolution trace
        force_mode: Override mode ('2D' or '3D') - used when frontend has 3D Generation View active
        use_gen_as_z: If True, use generation_number as Z axis (3D Generation View from 2D data)
    
    Returns:
        bytes: The GIF file as bytes, or None on error
    """
    viz_data = processor.get_visualization_data()
    if not viz_data.get('success'):
        return None
    
    generations = viz_data['generations']
    mode = force_mode or viz_data.get('mode', '2D')
    is_3d = mode == '3D'
    
    # Sort generations by number
    sorted_gens = sorted(
        [(k, v) for k, v in generations.items()],
        key=lambda x: x[1]['generation_number']
    )
    
    # Separate special items (negative gen numbers) from regular ones
    special_gens = [(k, v) for k, v in sorted_gens if v['generation_number'] < 0]
    regular_gens = [(k, v) for k, v in sorted_gens if v['generation_number'] >= 0]
    
    # Get evolution trace data if requested
    evolution_data = None
    if show_evolution:
        try:
            evo_result = _get_evolution_data(processor)
            if evo_result and evo_result.get('success'):
                evolution_data = evo_result.get('evolution_data')
        except Exception as e:
            print(f"Could not get evolution data for GIF: {e}")
    
    # Collect all points for consistent axis limits
    all_x, all_y, all_z = [], [], []
    for gen_key, gen_data in sorted_gens:
        gen_num = gen_data['generation_number']
        for p in gen_data['points']:
            all_x.append(p['x'])
            all_y.append(p['y'])
            if is_3d:
                if use_gen_as_z:
                    all_z.append(gen_num)
                elif 'z' in p:
                    all_z.append(p['z'])
    
    # Include evolution points in axis limits
    if evolution_data:
        all_x.extend(evolution_data.get('x', []))
        all_y.extend(evolution_data.get('y', []))
        if is_3d:
            if use_gen_as_z and 'text' in evolution_data:
                for txt in evolution_data['text']:
                    try:
                        gn = int(txt.replace('Generation: ', ''))
                        all_z.append(gn)
                    except:
                        pass
            elif 'z' in evolution_data:
                all_z.extend(evolution_data['z'])
    
    if not all_x:
        return None
    
    x_margin = (max(all_x) - min(all_x)) * 0.05 or 0.5
    y_margin = (max(all_y) - min(all_y)) * 0.05 or 0.5
    xlim = (min(all_x) - x_margin, max(all_x) + x_margin)
    ylim = (min(all_y) - y_margin, max(all_y) + y_margin)
    
    zlim = None
    if is_3d and all_z:
        z_margin = (max(all_z) - min(all_z)) * 0.05 or 0.5
        zlim = (min(all_z) - z_margin, max(all_z) + z_margin)
    
    # Parse evolution generation numbers for progressive animation
    evo_gen_numbers = []
    if evolution_data and 'text' in evolution_data:
        for txt in evolution_data['text']:
            try:
                gen_num = int(txt.replace('Generation: ', ''))
                evo_gen_numbers.append(gen_num)
            except:
                evo_gen_numbers.append(0)
    
    # Z-axis label
    z_label = 'Generation' if use_gen_as_z else 'Component 3'
    
    pil_frames = []
    dpi = 100
    figsize = (10, 7)
    
    if is_3d and rotation:
        # ── Phase 1: Generation animation with FIXED camera ──
        # Cap at 30 frames so the generation phase isn't too long
        step = max(1, len(regular_gens) // 30)
        frame_indices = list(range(0, len(regular_gens), step))
        if regular_gens and len(regular_gens) - 1 not in frame_indices:
            frame_indices.append(len(regular_gens) - 1)

        gen_frames = []
        for i, frame_idx in enumerate(frame_indices):
            fig = plt.figure(figsize=figsize, facecolor='#1e2329')
            ax = fig.add_subplot(111, projection='3d', facecolor='#1e2329')

            for gen_key, gen_data in special_gens:
                _plot_generation(ax, gen_key, gen_data, True, use_gen_as_z)

            gens_to_show = regular_gens[:frame_idx + 1]
            for gen_key, gen_data in gens_to_show:
                _plot_generation(ax, gen_key, gen_data, True, use_gen_as_z)

            current_max_gen = int(gens_to_show[-1][1]['generation_number']) if gens_to_show else 0

            if evolution_data:
                _plot_evolution_trace(ax, evolution_data, True, evo_gen_numbers,
                                    max_gen=current_max_gen, use_gen_as_z=use_gen_as_z)

            _style_3d_axes(ax, xlim, ylim, zlim, z_label)
            _proj = f'{mode} Projections' if lang == 'en' else f'Proyecciones {mode}'
            ax.set_title(f'{_proj} (Gen {current_max_gen})', color='white', fontsize=14, pad=10)

            # FIXED camera angle — rotation happens in Phase 2, not here
            ax.view_init(elev=25, azim=45)

            pil_img = _fig_to_pil(fig, dpi)
            gen_frames.append(pil_img)
            plt.close(fig)

        # ── Phase 2: Smooth 360° rotation with all data ──
        total_rot_frames = 90  # 4° per step → smooth full rotation
        rot_frames = []
        for frame_i in range(total_rot_frames):
            fig = plt.figure(figsize=figsize, facecolor='#1e2329')
            ax = fig.add_subplot(111, projection='3d', facecolor='#1e2329')

            for gen_key, gen_data in sorted_gens:
                _plot_generation(ax, gen_key, gen_data, True, use_gen_as_z)

            if evolution_data:
                _plot_evolution_trace(ax, evolution_data, True, evo_gen_numbers,
                                     max_gen=999999, use_gen_as_z=use_gen_as_z)

            _style_3d_axes(ax, xlim, ylim, zlim, z_label)
            title_proj = '3D Projections' if lang == 'en' else 'Proyecciones 3D'
            title_space = 'Semantic Space' if lang == 'en' else 'Espacio Semántico'
            ax.set_title(f'{title_proj} - {title_space}', color='white', fontsize=14, pad=10)

            angle = (frame_i / total_rot_frames) * 360
            ax.view_init(elev=25, azim=angle)

            pil_img = _fig_to_pil(fig, dpi)
            rot_frames.append(pil_img)
            plt.close(fig)

        # Per-frame durations:
        # - Gen animation: 150ms each (shows progress clearly)
        # - Rotation: 60ms each (~5.4s full spin, looks smooth)
        # - Last frame: 1500ms hold before loop
        pil_frames = gen_frames + rot_frames
        frame_durations = [150] * len(gen_frames) + [60] * len(rot_frames)
        if frame_durations:
            frame_durations[-1] = 1500

    else:
        # ── Generation-by-generation GIF (2D or 3D without rotation) ──
        step = max(1, len(regular_gens) // 30)  # cap at ~30 gen frames
        frame_indices = list(range(0, len(regular_gens), step))
        if regular_gens and len(regular_gens) - 1 not in frame_indices:
            frame_indices.append(len(regular_gens) - 1)

        for frame_idx in frame_indices:
            if is_3d:
                fig = plt.figure(figsize=figsize, facecolor='#1e2329')
                ax = fig.add_subplot(111, projection='3d', facecolor='#1e2329')
            else:
                fig, ax = plt.subplots(figsize=figsize, facecolor='#1e2329')
                ax.set_facecolor('#1e2329')

            for gen_key, gen_data in special_gens:
                _plot_generation(ax, gen_key, gen_data, is_3d, use_gen_as_z)

            gens_to_show = regular_gens[:frame_idx + 1]
            for gen_key, gen_data in gens_to_show:
                _plot_generation(ax, gen_key, gen_data, is_3d, use_gen_as_z)

            current_max_gen = 0
            if gens_to_show:
                current_max_gen = int(gens_to_show[-1][1]['generation_number'])

            if evolution_data:
                _plot_evolution_trace(ax, evolution_data, is_3d, evo_gen_numbers,
                                      max_gen=current_max_gen, use_gen_as_z=use_gen_as_z)

            _proj = f'{mode} Projections' if lang == 'en' else f'Proyecciones {mode}'
            _gen_label = 'Gen'
            title = f'{_proj} ({_gen_label} {current_max_gen})' if gens_to_show else _proj
            ax.set_title(title, color='white', fontsize=14, pad=10)

            if is_3d:
                _style_3d_axes(ax, xlim, ylim, zlim, z_label)
                ax.view_init(elev=25, azim=45)
            else:
                _style_2d_axes(ax, xlim, ylim)

            pil_img = _fig_to_pil(fig, dpi)
            pil_frames.append(pil_img)
            plt.close(fig)

        if pil_frames:
            frame_durations = [120] * len(pil_frames)
            frame_durations[-1] = 2000  # 2-second hold on last frame
        else:
            frame_durations = 120

    if not pil_frames:
        return None

    return _encode_gif(pil_frames, frame_durations)



def generate_convergence_gif(processor):
    """
    Generate animated GIF of convergence plot matching the Plotly dark theme style.
    """
    conv_result = processor.get_convergence_data()
    if not conv_result or not conv_result.get('success'):
        return None
    
    data = conv_result['convergence_data']
    gens = data.get('generation', [])
    best = data.get('best_fitness', [])
    mean = data.get('mean_fitness', [])
    
    if not gens or not best:
        return None
    
    pil_frames = []
    dpi = 100
    figsize = (10, 6)
    
    # Determine steps
    unique_gens = sorted(set(gens))
    step = max(1, len(unique_gens) // 15)
    gen_steps = unique_gens[::step]
    if unique_gens[-1] not in gen_steps:
        gen_steps.append(unique_gens[-1])
    
    # Fixed axis limits
    y_vals = best + (mean if mean else [])
    y_min_val = min(y_vals)
    y_max_val = max(y_vals)
    y_range = y_max_val - y_min_val or 1
    y_min = y_min_val - y_range * 0.1
    y_max = y_max_val + y_range * 0.1
    
# Obtener colores de las generaciones según la paleta actual
    gen_colors = {}
    try:
        viz_data = processor.get_visualization_data()
        if viz_data and viz_data.get('generations'):
            for gk, gd in viz_data['generations'].items():
                gnum = gd.get('generation_number', -1)
                if gnum >= 0:
                    raw_color = gd.get('color', '#10b981')
                    gen_colors[gnum] = convert_color(raw_color)
    except Exception:
        pass

    for target_gen in gen_steps:
        fig, ax = plt.subplots(figsize=figsize, facecolor='#1e2329')
        ax.set_facecolor('#1e2329')

        x_data    = [g for g in gens if g <= target_gen]
        best_data = [b for g, b in zip(gens, best) if g <= target_gen]
        mean_data = [m for g, m in zip(gens, mean) if g <= target_gen] if mean else []

        if x_data:
            # Dibujar segmento a segmento con el color de cada generación
            seg_gens = sorted(set(x_data))
            for idx in range(len(seg_gens)):
                g_start = seg_gens[idx]
                g_end   = seg_gens[idx + 1] if idx + 1 < len(seg_gens) else g_start

                # Color del segmento según paleta
                if gen_colors:
                    closest = min(gen_colors.keys(), key=lambda k: abs(k - g_start))
                    seg_color = gen_colors[closest]
                else:
                    seg_color = '#10b981'

                xi = [g for g in x_data if g_start <= g <= g_end]
                bi = [b for g, b in zip(x_data, best_data) if g_start <= g <= g_end]
                mi = [m for g, m in zip(x_data, mean_data) if g_start <= g <= g_end] if mean_data else []

                if len(xi) >= 2:
                    ax.plot(xi, bi, '-',  color=seg_color, linewidth=2.5, alpha=0.95)
                    ax.scatter(xi, bi, c=seg_color, s=12, zorder=5, alpha=0.8)
                    if mi:
                        ax.plot(xi, mi, '--', color=seg_color, linewidth=2, alpha=0.5)

            # Leyenda
            from matplotlib.lines import Line2D
            first_color = list(gen_colors.values())[0] if gen_colors else '#10b981'
            last_color  = list(gen_colors.values())[-1] if gen_colors else '#10b981'
            legend_elements = [
                Line2D([0], [0], color=first_color, linewidth=2.5, label='Best Fitness'),
                Line2D([0], [0], color=last_color,  linestyle='--', linewidth=2, label='Mean Fitness'),
            ]
            ax.legend(handles=legend_elements, loc='upper right',
                     facecolor='#2d3748', edgecolor='#4a5568',
                     labelcolor='white', fontsize=10, framealpha=0.9)

        ax.set_xlim(min(gens) - 5, max(gens) + 5)
        ax.set_ylim(y_min, y_max)
        ax.set_xlabel('Generation', color='#a0aec0', fontsize=12)
        ax.set_ylabel('Fitness',    color='#a0aec0', fontsize=12)
        ax.set_title('Fitness Convergence', color='white', fontsize=16, pad=12)
        ax.tick_params(colors='#a0aec0', labelsize=10)
        ax.spines['bottom'].set_color('#4a5568')
        ax.spines['left'].set_color('#4a5568')
        ax.spines['top'].set_color('#4a5568')
        ax.spines['right'].set_color('#4a5568')
        ax.grid(True, alpha=0.15, color='#718096', linestyle='-')

        plt.tight_layout()
        pil_img = _fig_to_pil(fig, dpi)
        pil_frames.append(pil_img)
        plt.close(fig)
    
    if pil_frames:
        frame_durations = [80] * len(pil_frames)
        frame_durations[-1] = 2000  # 2-second hold on last frame
    else:
        frame_durations = 80

    if not pil_frames:
        return None

    return _encode_gif(pil_frames, frame_durations)


# ========== HELPER: GET EVOLUTION DATA ==========

def _get_evolution_data(processor):
    """Get evolution trace data from the processor."""
    try:
        active_viz = processor.viz_auto.get_active_visualization()
        if not active_viz:
            return None
        
        if not hasattr(processor, 'df_original_full') or processor.df_original_full is None:
            return None
        
        df = processor.df_original_full
        col_names_lower = [str(col).lower().strip() for col in df.columns]
        
        evo1_idx = evo2_idx = evo3_idx = gen2_idx = None
        
        for i, name in enumerate(col_names_lower):
            if 'evolution 1' in name or 'evolution1' in name:
                evo1_idx = i
            elif 'evolution 2' in name or 'evolution2' in name:
                evo2_idx = i
            elif 'evolution 3' in name or 'evolution3' in name:
                evo3_idx = i
            elif 'generation 2' in name or 'generacion 2' in name or 'gen 2' in name:
                gen2_idx = i
        
        if evo1_idx is None and len(df.columns) > 3:
            evo1_idx = 3
        if evo2_idx is None and len(df.columns) > 4:
            evo2_idx = 4
        if gen2_idx is None and len(df.columns) > 5:
            gen2_idx = 5
        
        if evo1_idx is None or evo2_idx is None or gen2_idx is None:
            return None
        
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
            return None
        
        return {'success': True, 'evolution_data': evolution_data}
    
    except Exception as e:
        print(f"Error getting evolution data: {e}")
        return None


# ========== HELPER FUNCTIONS ==========

def _fig_to_pil(fig, dpi):
    """Convert a matplotlib figure to a PIL Image."""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight',
               facecolor=fig.get_facecolor(), edgecolor='none')
    buf.seek(0)
    img = Image.open(buf).convert('RGBA')
    background = Image.new('RGBA', img.size, (30, 35, 41, 255))
    background.paste(img, mask=img.split()[3])
    return background.convert('RGB')


def _encode_gif(pil_frames, duration_ms):
    """Encode a list of PIL Images into a GIF and return bytes.

    duration_ms can be:
      - int: all frames use the same duration
      - list[int]: per-frame durations (must match len(pil_frames))
    """
    gif_buffer = io.BytesIO()
    pil_frames[0].save(
        gif_buffer,
        format='GIF',
        save_all=True,
        append_images=pil_frames[1:],
        duration=duration_ms,  # Pillow accepts int or list
        loop=0,
        optimize=True
    )
    gif_buffer.seek(0)
    return gif_buffer.getvalue()


def _plot_generation(ax, gen_key, gen_data, is_3d, use_gen_as_z=False):
    """Plot a single generation's points with color conversion."""
    points = gen_data['points']
    if not points:
        return
    
    xs = [p['x'] for p in points]
    ys = [p['y'] for p in points]
    raw_color = gen_data.get('color', '#888888')
    color = convert_color(raw_color)
    
    marker = 'o'
    size = 12
    gen_key_lower = gen_key.lower()
    
    if 'target' in gen_key_lower:
        marker = 'x'
        size = 40
        color = '#10b981'
    elif 'initial' in gen_key_lower or gen_key_lower.endswith('gen 0'):
        marker = '^'
        size = 22
    elif 'random' in gen_key_lower:
        marker = 'v'
        size = 22
    elif 'best' in gen_key_lower:
        marker = '*'
        size = 50
        color = '#ef4444'
    
    if is_3d:
        gen_num = gen_data.get('generation_number', 0)
        if use_gen_as_z:
            zs = [gen_num for _ in points]  # Use generation number as Z
        else:
            zs = [p.get('z', 0) for p in points]
        ax.scatter(xs, ys, zs, c=color, marker=marker, s=size, alpha=0.7)
    else:
        ax.scatter(xs, ys, c=color, marker=marker, s=size, alpha=0.7)


def _plot_evolution_trace(ax, evolution_data, is_3d, evo_gen_numbers, max_gen=999999, use_gen_as_z=False):
    """Plot the best evolution trace, clipped to max_gen for progressive animation."""
    xs = evolution_data.get('x', [])
    ys = evolution_data.get('y', [])
    
    if len(xs) < 2:
        return
    
    # Filter points up to max_gen
    filtered_xs = []
    filtered_ys = []
    filtered_zs = []
    
    has_z = is_3d and not use_gen_as_z and 'z' in evolution_data and len(evolution_data['z']) == len(xs)
    zs = evolution_data.get('z', []) if has_z else []
    
    for i, gen in enumerate(evo_gen_numbers):
        if gen <= max_gen:
            filtered_xs.append(xs[i])
            filtered_ys.append(ys[i])
            if use_gen_as_z:
                filtered_zs.append(gen)  # Use gen number as Z
            elif has_z:
                filtered_zs.append(zs[i])
    
    if len(filtered_xs) < 2:
        return
    
    if is_3d and filtered_zs:
        ax.plot(filtered_xs, filtered_ys, filtered_zs, color='#ef4444', linewidth=2.5, alpha=0.85)
        ax.scatter(filtered_xs, filtered_ys, filtered_zs, c='#ef4444', marker='D', s=20, alpha=0.9, zorder=5)
    else:
        ax.plot(filtered_xs, filtered_ys, color='#ef4444', linewidth=2.5, alpha=0.85)
        ax.scatter(filtered_xs, filtered_ys, c='#ef4444', marker='D', s=20, alpha=0.9, zorder=5)


def _style_3d_axes(ax, xlim, ylim, zlim=None, z_label='Component 3'):
    """Style 3D axes to match the dark theme."""
    ax.set_xlabel('Component 1', color='#a0aec0', fontsize=10)
    ax.set_ylabel('Component 2', color='#a0aec0', fontsize=10)
    ax.set_zlabel(z_label, color='#a0aec0', fontsize=10)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    if zlim:
        ax.set_zlim(zlim)
    ax.tick_params(colors='#a0aec0', labelsize=8)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor('#4a5568')
    ax.yaxis.pane.set_edgecolor('#4a5568')
    ax.zaxis.pane.set_edgecolor('#4a5568')
    ax.xaxis._axinfo['grid']['color'] = (1, 1, 1, 0.1)
    ax.yaxis._axinfo['grid']['color'] = (1, 1, 1, 0.1)
    ax.zaxis._axinfo['grid']['color'] = (1, 1, 1, 0.1)


def _style_2d_axes(ax, xlim, ylim):
    """Style 2D axes to match the dark theme."""
    ax.set_xlabel('Component 1', color='#a0aec0', fontsize=10)
    ax.set_ylabel('Component 2', color='#a0aec0', fontsize=10)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.tick_params(colors='#a0aec0', labelsize=9)
    ax.spines['bottom'].set_color('#4a5568')
    ax.spines['left'].set_color('#4a5568')
    ax.spines['top'].set_color('#4a5568')
    ax.spines['right'].set_color('#4a5568')
    ax.grid(True, alpha=0.1, color='#718096', linestyle='-')