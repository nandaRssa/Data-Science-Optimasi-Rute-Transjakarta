"""
Route optimization utilities using normalized Transjakarta graph
Focused on main halte (274 stops) with realistic corridor connections
"""
import pickle
import math
import heapq
import pandas as pd
import numpy as np
import networkx as nx
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# Load models and data
MODELS_DIR = Path(__file__).parent.parent / 'models'

# ============================================================================
# DEBUG: Graph Loading Information
# ============================================================================
GRAPH_LOAD_STATUS = {
    'graph_loaded': False,
    'halte_loaded': False,
    'corridors_loaded': False,
    'total_haltes': 0,
    'total_connections': 0,
    'graph_type': 'unknown',
    'error_messages': []
}

# Load graph and mappings
try:
    with open(MODELS_DIR / 'route_graph.pkl', 'rb') as f:
        ROUTE_GRAPH = pickle.load(f)
    GRAPH_LOAD_STATUS['graph_loaded'] = True
    GRAPH_LOAD_STATUS['total_haltes'] = len(ROUTE_GRAPH.nodes())
    GRAPH_LOAD_STATUS['total_connections'] = len(ROUTE_GRAPH.edges())
except Exception as e:
    ROUTE_GRAPH = None
    error_msg = f"Failed to load route_graph.pkl: {str(e)}"
    GRAPH_LOAD_STATUS['error_messages'].append(error_msg)

try:
    with open(MODELS_DIR / 'halte_mapping.pkl', 'rb') as f:
        halte_data = pickle.load(f)
        HALTE_CODE_TO_NAME = halte_data['code_to_name']
        HALTE_NAME_TO_CODE = halte_data['name_to_code']
    GRAPH_LOAD_STATUS['halte_loaded'] = True
except Exception as e:
    HALTE_CODE_TO_NAME = {}
    HALTE_NAME_TO_CODE = {}
    error_msg = f"Failed to load halte_mapping.pkl: {str(e)}"
    GRAPH_LOAD_STATUS['error_messages'].append(error_msg)

try:
    with open(MODELS_DIR / 'corridor_info.pkl', 'rb') as f:
        CORRIDOR_INFO = pickle.load(f)
    GRAPH_LOAD_STATUS['corridors_loaded'] = True
except Exception as e:
    CORRIDOR_INFO = {}
    error_msg = f"Failed to load corridor_info.pkl: {str(e)}"
    GRAPH_LOAD_STATUS['error_messages'].append(error_msg)

try:
    with open(MODELS_DIR / 'graph_stats.pkl', 'rb') as f:
        graph_stats = pickle.load(f)
        GRAPH_LOAD_STATUS['graph_type'] = graph_stats.get('graph_type', 'unknown')
except:
    pass

# Try to load ML models
try:
    with open(MODELS_DIR / 'model_clf_crowding.pkl', 'rb') as f:
        MODEL_CROWDING = pickle.load(f)
except:
    MODEL_CROWDING = None

try:
    with open(MODELS_DIR / 'model_reg_traveltime.pkl', 'rb') as f:
        MODEL_TRAVELTIME = pickle.load(f)
except:
    MODEL_TRAVELTIME = None

try:
    with open(MODELS_DIR / 'stop_coordinates.pkl', 'rb') as f:
        STOP_COORDINATES = pickle.load(f)
except:
    STOP_COORDINATES = {}

# ============================================================================
# DEBUG: Print initialization status
# ============================================================================
print("\n" + "="*70)
print("ROUTE OPTIMIZER INITIALIZATION STATUS")
print("="*70)
if GRAPH_LOAD_STATUS['graph_loaded']:
    print(f"✓ Graph loaded successfully!")
    print(f"  → Halte (main stops): {GRAPH_LOAD_STATUS['total_haltes']:,}")
    print(f"  → Connections: {GRAPH_LOAD_STATUS['total_connections']:,}")
    print(f"  → Type: {GRAPH_LOAD_STATUS['graph_type']}")
else:
    print("✗ Graph failed to load!")
if GRAPH_LOAD_STATUS['halte_loaded']:
    print(f"✓ Halte mapping loaded ({len(HALTE_CODE_TO_NAME)} halte)")
else:
    print("✗ Halte mapping failed to load!")
if GRAPH_LOAD_STATUS['corridors_loaded']:
    print(f"✓ Corridor info loaded ({len(CORRIDOR_INFO)} corridors)")
else:
    print("✗ Corridor info failed to load!")
if GRAPH_LOAD_STATUS['error_messages']:
    print("\nErrors encountered:")
    for err in GRAPH_LOAD_STATUS['error_messages']:
        print(f"  ⚠️  {err}")
print("="*70 + "\n")


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in kilometers"""
    R = 6371
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def calculate_route_distance(path: List[str]) -> Tuple[float, str]:
    """
    Calculate total distance of a route in kilometers.
    Returns (distance, quality) where quality is 'akurat' or 'kasar'
    """
    total_distance = 0.0
    fallback_count = 0
    total_segments = len(path) - 1

    for i in range(len(path) - 1):
        halte_from = path[i]
        halte_to = path[i + 1]

        distance = None

        if ROUTE_GRAPH and ROUTE_GRAPH.has_edge(halte_from, halte_to):
            edge_data = ROUTE_GRAPH[halte_from][halte_to]
            if 'distance' in edge_data:
                distance = edge_data['distance']

        if distance is None and STOP_COORDINATES:
            coords_from = STOP_COORDINATES.get(halte_from)
            coords_to = STOP_COORDINATES.get(halte_to)
            if coords_from and coords_to:
                distance = haversine_distance(coords_from[0], coords_from[1],
                                             coords_to[0], coords_to[1])

        if distance is None:
            distance = 1.0
            fallback_count += 1

        total_distance += distance

    quality = 'akurat' if fallback_count / max(total_segments, 1) < 0.5 else 'kasar'
    return round(total_distance, 2), quality


def get_speed_by_hour(hour: int) -> float:
    """Get average speed in km/h based on time of day"""
    if 7 <= hour <= 9 or 17 <= hour <= 19:
        return 15.0
    elif 22 <= hour or hour <= 2:
        return 28.0
    else:
        return 25.0


def calculate_realistic_travel_time(path: List[str], hour: int = 8,
                                     crowding: str = 'Normal') -> Dict:
    """
    Calculate realistic travel time with all components.
    Returns dict with time_breakdown and estimation_quality
    """
    total_distance, quality = calculate_route_distance(path)
    num_stops = len(path)
    num_segments = max(num_stops - 1, 1)

    speed = get_speed_by_hour(hour)

    travel_time = predict_travel_time(total_distance, hour, crowding)

    first_wait = 7 if crowding == 'Padat' else (5 if crowding == 'Normal' else 3)

    intermediate_wait = (num_stops - 2) * 2 if num_stops > 2 else 0

    transfer_time = 0
    transfer_count = 0

    if ROUTE_GRAPH:
        corridors_used = set()
        for i in range(len(path) - 1):
            if ROUTE_GRAPH.has_edge(path[i], path[i+1]):
                edge_data = ROUTE_GRAPH[path[i]][path[i+1]]
                if 'corridors' in edge_data:
                    current_corridors = edge_data['corridors']
                    if i > 0 and ROUTE_GRAPH.has_edge(path[i-1], path[i]):
                        prev_edge = ROUTE_GRAPH[path[i-1]][path[i]]
                        prev_corridors = prev_edge.get('corridors', set())
                        if current_corridors != prev_corridors:
                            transfer_time += 6
                            transfer_count += 1
                    corridors_used.update(current_corridors)
        if len(corridors_used) > 1:
            transfer_time = max(transfer_time, (len(corridors_used) - 1) * 6)

    total_time = travel_time + first_wait + intermediate_wait + transfer_time
    total_time = max(total_time, 5)
    total_time = min(total_time, 180)

    return {
        'total_distance_km': total_distance,
        'time_breakdown': {
            'travel_time': round(travel_time, 1),
            'waiting_time': first_wait + intermediate_wait,
            'transfer_time': transfer_time,
            'total': round(total_time, 1)
        },
        'estimation_quality': quality,
        'speed_kmh': speed,
        'actual_transfers': transfer_count
    }


def count_corridor_switches(path: List[str]) -> int:
    """Count actual corridor changes along a path"""
    switches = 0
    if not ROUTE_GRAPH:
        return switches
    for i in range(1, len(path) - 1):
        prev_edge = ROUTE_GRAPH.get_edge_data(path[i-1], path[i])
        curr_edge = ROUTE_GRAPH.get_edge_data(path[i], path[i+1])
        if prev_edge and curr_edge:
            prev_corridors = set(prev_edge.get('corridors', []))
            curr_corridors = set(curr_edge.get('corridors', []))
            if prev_corridors and curr_corridors and prev_corridors != curr_corridors:
                switches += 1
    return switches


def get_halte_code(identifier: str) -> Optional[str]:
    """Get halte code from either code or name"""
    identifier = str(identifier).strip()
    
    if identifier in HALTE_CODE_TO_NAME:
        return identifier
    
    if identifier in HALTE_NAME_TO_CODE:
        return HALTE_NAME_TO_CODE[identifier]
    
    return None


def get_halte_name(code: str) -> str:
    """Get halte name from code"""
    return HALTE_CODE_TO_NAME.get(str(code).strip(), "Unknown Halte")


def get_all_halte_names() -> List[str]:
    """Get all halte names (human-readable), sorted"""
    return sorted([name for name in HALTE_CODE_TO_NAME.values() if name and name != "Unknown Halte"])


def find_k_shortest_paths(G, source, target, k=3, weight='weight', max_attempts=20):
    """
    Find k shortest paths using Yen's algorithm approach
    Returns list of paths, each as a list of node codes
    """
    paths = []
    removed_edges = []
    attempts = 0
    
    try:
        # Find first shortest path
        path = nx.shortest_path(G, source, target, weight=weight)
        if path and len(path) >= 2:
            paths.append(path)
        else:
            return paths
        
        # Find alternative paths by temporarily removing edges from previous paths
        while len(paths) < k and attempts < max_attempts:
            attempts += 1
            
            # Create a copy of the graph
            G_temp = G.copy()
            
            # Remove edges from previously found paths (except last edge)
            for removed_edge in removed_edges:
                if G_temp.has_edge(removed_edge[0], removed_edge[1]):
                    G_temp.remove_edge(removed_edge[0], removed_edge[1])
            
            # Remove edges from the last found path (progressively)
            last_path = paths[-1]
            for i in range(len(last_path) - 1):
                edge = (last_path[i], last_path[i + 1])
                if G_temp.has_edge(edge[0], edge[1]):
                    G_temp.remove_edge(edge[0], edge[1])
                    removed_edges.append(edge)
                    
                    # Try to find alternative path
                    try:
                        if nx.has_path(G_temp, source, target):
                            alt_path = nx.shortest_path(G_temp, source, target, weight=weight)
                            if alt_path and len(alt_path) >= 2 and alt_path not in paths:
                                paths.append(alt_path)
                                break
                    except:
                        pass
                
                # Stop trying if we found enough paths
                if len(paths) >= k:
                    break
            
            # If we couldn't find more paths, break
            if len(paths) <= len(paths):
                if attempts > 5:
                    break
    
    except Exception as e:
        print(f"Error in find_k_shortest_paths: {e}")
    
    return paths


def extract_route_info(path, source_code, target_code, hour: int = 8):
    """
    Extract route information from a path (list of halte codes)
    Returns route dict with halte list and corridors
    """
    if not path or len(path) < 2:
        return None

    halte_list = []
    corridors = set()

    for i, halte_code in enumerate(path):
        halte_name = get_halte_name(halte_code)
        halte_list.append({
            'code': halte_code,
            'name': halte_name,
            'sequence': i + 1
        })

        if i < len(path) - 1:
            next_code = path[i + 1]
            if ROUTE_GRAPH.has_edge(halte_code, next_code):
                edge_data = ROUTE_GRAPH[halte_code][next_code]
                if 'corridors' in edge_data:
                    corridors.update(edge_data['corridors'])

    crowding = predict_crowding_level(hour)
    travel_data = calculate_realistic_travel_time(path, hour, crowding)

    route = {
        'source': get_halte_name(source_code),
        'target': get_halte_name(target_code),
        'num_stops': len(path),
        'num_transfers': travel_data.get('actual_transfers', count_corridor_switches(path)),
        'haltes': halte_list,
        'corridors': list(corridors)[:3],
        'estimated_time': travel_data['time_breakdown']['total'],
        'path_length': len(path),
        'total_distance_km': travel_data['total_distance_km'],
        'time_breakdown': travel_data['time_breakdown'],
        'estimation_quality': travel_data['estimation_quality']
    }

    return route


def get_route_recommendations(source: str, target: str, hour: int = 8, num_routes: int = 2) -> Dict:
    """Get route recommendations with alternative routes"""
    if not ROUTE_GRAPH:
        return {
            'success': False,
            'error': '❌ Graph not loaded. Please run build_routing_graph.py first.',
            'routes': []
        }
    
    # Check if using dummy graph
    validation = validate_graph()
    if validation['is_dummy']:
        return {
            'success': False,
            'error': '❌ DUMMY/TESTING graph detected. Please run build_routing_graph.py to load real graph.',
            'routes': []
        }
    
    source_code = get_halte_code(source)
    target_code = get_halte_code(target)
    
    if not source_code:
        return {
            'success': False,
            'error': f'❌ Source halte "{source}" not found in graph',
            'routes': []
        }
    
    if not target_code:
        return {
            'success': False,
            'error': f'❌ Target halte "{target}" not found in graph',
            'routes': []
        }
    
    if source_code == target_code:
        return {
            'success': False,
            'error': '❌ Source and target must be different',
            'routes': []
        }
    
    try:
        if not nx.has_path(ROUTE_GRAPH, source_code, target_code):
            return {
                'success': False,
                'error': f'❌ No route available between {get_halte_name(source_code)} and {get_halte_name(target_code)} (disconnected components)',
                'routes': []
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'❌ Routing error: {str(e)}',
            'routes': []
        }
    
    routes = []
    unique_corridor_sets = []
    
    try:
        # Find k shortest paths (default k=2, can be up to 3)
        paths = find_k_shortest_paths(ROUTE_GRAPH, source_code, target_code, k=min(num_routes + 1, 3))
        
        if not paths:
            return {
                'success': False,
                'error': f'❌ Could not compute paths between {get_halte_name(source_code)} and {get_halte_name(target_code)}',
                'routes': []
            }
        
        # Extract route info for each path
        for path in paths:
            route_info = extract_route_info(path, source_code, target_code, hour)
            
            if route_info and route_info['haltes']:
                # Get the corridor set as a hashable tuple
                corridor_set = tuple(sorted(route_info['corridors']))
                
                # Check if we already have a route with the same corridors
                if corridor_set not in unique_corridor_sets:
                    route_info['success'] = True
                    route_info['algorithm'] = 'Path Finding'
                    routes.append(route_info)
                    unique_corridor_sets.append(corridor_set)
                
                # Stop if we have enough routes
                if len(routes) >= num_routes:
                    break
    
    except Exception as e:
        print(f"Routing error: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': f'❌ Error finding route: {str(e)}',
            'routes': []
        }
    
    # If we only found one path, try to add nearby alternative corridors
    if len(routes) < num_routes and len(routes) == 1:
        try:
            # Try to find alternative by relaxing the weight constraint
            modified_graph = ROUTE_GRAPH.copy()
            for u, v, data in modified_graph.edges(data=True):
                if 'weight' in data:
                    data['weight'] = data['weight'] * 1.2
            
            alt_path = nx.shortest_path(modified_graph, source_code, target_code, weight='weight')
            if alt_path and len(alt_path) >= 2 and alt_path not in paths:
                alt_info = extract_route_info(alt_path, source_code, target_code, hour)
                if alt_info:
                    corridor_set = tuple(sorted(alt_info['corridors']))
                    if corridor_set not in unique_corridor_sets:
                        alt_info['success'] = True
                        alt_info['algorithm'] = 'Alternative Path'
                        routes.append(alt_info)
        except:
            pass
    
    return {
        'success': len(routes) > 0,
        'source': get_halte_name(source_code),
        'target': get_halte_name(target_code),
        'num_routes': len(routes),
        'routes': routes
    }


def predict_travel_time(distance: float, hour: int, crowding: str) -> int:
    """Predict base travel time in minutes (pure travel, no waiting/transfer)

    Uses speed-based deterministic formula. Speed varies by time of day,
    so no separate rush hour/night multiplier is needed.
    ML model disabled because it requires a feature scaler that is not available.
    """
    speed = get_speed_by_hour(hour)
    base_time = max((distance / speed) * 60, 3)

    if crowding == 'Padat':
        base_time *= 1.2
    elif crowding == 'Sepi':
        base_time *= 0.8

    return max(int(base_time), 5)


def predict_crowding_level(hour: int, day_type: str = 'weekday') -> str:
    """Predict crowding level"""
    try:
        if MODEL_CROWDING:
            X = np.array([[hour, 1 if day_type == 'weekday' else 0, 0]])
            prediction = MODEL_CROWDING.predict(X)[0]
            levels = {0: 'Sepi', 1: 'Normal', 2: 'Padat'}
            return levels.get(int(prediction), 'Normal')
    except:
        pass
    
    if hour in [7, 8, 9, 17, 18, 19]:
        return 'Padat'
    elif hour in [10, 11, 13, 14, 15, 16]:
        return 'Normal'
    else:
        return 'Sepi'


def get_weather_data(hour: int = 8) -> Dict:
    """Get weather simulation"""
    conditions = ['Cerah', 'Berawan', 'Hujan Ringan', 'Hujan Deras']
    return {
        'hour': hour,
        'condition': np.random.choice(conditions),
        'temperature': np.random.randint(25, 35),
        'humidity': np.random.randint(60, 90)
    }


def format_route_output(route_data: Dict) -> str:
    """Format route for display"""
    if not route_data.get('success'):
        return f"❌ {route_data.get('error', 'Tidak ada rute tersedia')}"
    
    output = []
    output.append(f"✅ RUTE DITEMUKAN")
    output.append(f"📍 {route_data['source']} → {route_data['target']}")
    output.append(f"⏱️  Waktu: ~{route_data['estimated_time']} menit")
    output.append(f"🚌 Halte: {route_data['num_stops']}")
    
    if route_data['num_transfers'] > 0:
        output.append(f"🔄 Pindahan: {route_data['num_transfers']}")
    
    if route_data['corridors']:
        output.append(f"🛣️  Koridor: {', '.join(route_data['corridors'][:2])}")
    
    output.append("\n📋 Rute:")
    for halte in route_data['haltes'][:10]:
        prefix = "🔵" if halte['sequence'] == 1 else "🟡" if halte['sequence'] == len(route_data['haltes']) else "⚪"
        output.append(f"  {prefix} {halte['sequence']}. {halte['name']}")
    
    if len(route_data['haltes']) > 10:
        output.append(f"  ... dan {len(route_data['haltes']) - 10} halte lainnya")
    
    return "\n".join(output)


def get_graph_stats() -> Dict:
    """Get graph statistics"""
    if not ROUTE_GRAPH:
        return {'total_haltes': 0, 'total_connections': 0}
    
    return {
        'total_haltes': len(ROUTE_GRAPH.nodes()),
        'total_connections': len(ROUTE_GRAPH.edges()),
        'total_corridors': len(CORRIDOR_INFO),
        'avg_connections': 2 * len(ROUTE_GRAPH.edges()) / max(len(ROUTE_GRAPH.nodes()), 1)
    }


def get_debug_info() -> Dict:
    """Get comprehensive debug information about the system"""
    debug_info = {
        'graph_status': GRAPH_LOAD_STATUS.copy(),
        'halte_count': len(HALTE_CODE_TO_NAME),
        'corridor_count': len(CORRIDOR_INFO),
    }
    
    if ROUTE_GRAPH:
        try:
            # Calculate connectivity metrics
            weakly_connected = list(nx.weakly_connected_components(ROUTE_GRAPH))
            largest_cc = max(weakly_connected, key=len) if weakly_connected else []
            
            in_degree = dict(ROUTE_GRAPH.in_degree())
            out_degree = dict(ROUTE_GRAPH.out_degree())
            
            debug_info['graph_info'] = {
                'nodes': len(ROUTE_GRAPH.nodes()),
                'edges': len(ROUTE_GRAPH.edges()),
                'connected_components': len(weakly_connected),
                'largest_component_size': len(largest_cc),
                'largest_component_coverage': f"{len(largest_cc)/len(ROUTE_GRAPH.nodes())*100:.1f}%" if len(ROUTE_GRAPH.nodes()) > 0 else "0%",
                'average_degree': 2 * len(ROUTE_GRAPH.edges()) / max(len(ROUTE_GRAPH.nodes()), 1),
                'min_degree': min((in_degree.get(node, 0) + out_degree.get(node, 0) for node in ROUTE_GRAPH.nodes()), default=0),
                'max_degree': max((in_degree.get(node, 0) + out_degree.get(node, 0) for node in ROUTE_GRAPH.nodes()), default=0),
            }
        except Exception as e:
            debug_info['graph_info'] = {'error': str(e)}
    else:
        debug_info['graph_info'] = {'error': 'Graph not loaded'}
    
    return debug_info


def validate_graph() -> Dict:
    """Validate the graph has real data (not dummy)"""
    validation = {
        'is_valid': False,
        'is_dummy': False,
        'messages': []
    }
    
    if not ROUTE_GRAPH:
        validation['messages'].append('❌ Graph not loaded')
        return validation
    
    num_haltes = len(ROUTE_GRAPH.nodes())
    num_connections = len(ROUTE_GRAPH.edges())
    
    # Dummy graph has ~50 haltes and ~55 connections
    # Real graph has ~3601 haltes and ~4280 connections
    
    if num_haltes < 100 or num_connections < 100:
        validation['is_dummy'] = True
        validation['messages'].append(
            f'⚠️  WARNING: Appears to be DUMMY/TESTING graph with only {num_haltes} halte and {num_connections} connections'
        )
    
    if num_haltes >= 3500 and num_connections >= 4000:
        validation['is_valid'] = True
        validation['messages'].append(f'✓ Real graph detected: {num_haltes:,} halte, {num_connections:,} connections')
    elif num_haltes >= 1000 and num_connections >= 500:
        validation['is_valid'] = True
        validation['messages'].append(f'✓ Valid production graph: {num_haltes:,} halte, {num_connections:,} connections')
    
    # Test if majority of haltes can find paths
    if ROUTE_GRAPH and validation['is_valid']:
        try:
            # Sample test: check if largest component is well-connected
            weakly_connected = list(nx.weakly_connected_components(ROUTE_GRAPH))
            largest_cc = max(weakly_connected, key=len)
            coverage = len(largest_cc) / len(ROUTE_GRAPH.nodes()) * 100
            
            if coverage < 40:
                validation['messages'].append(f'⚠️  Graph has low connectivity: {coverage:.1f}% of nodes in largest component')
            else:
                validation['messages'].append(f'✓ Graph connectivity good: {coverage:.1f}% of nodes in largest component')
        except:
            pass
    
    return validation


def print_debug_info():
    """Print debug information to console"""
    debug = get_debug_info()
    validation = validate_graph()
    
    print("\n" + "="*70)
    print("ROUTE OPTIMIZER DEBUG INFORMATION")
    print("="*70)
    
    print("\n[LOAD STATUS]")
    for key, value in debug['graph_status'].items():
        if key != 'error_messages':
            status_symbol = "✓" if value and value != 0 else "✗"
            print(f"  {status_symbol} {key}: {value}")
    
    print("\n[GRAPH INFO]")
    if 'graph_info' in debug and 'error' not in debug['graph_info']:
        for key, value in debug['graph_info'].items():
            print(f"  • {key}: {value}")
    else:
        print(f"  ✗ {debug.get('graph_info', {}).get('error', 'Unknown error')}")
    
    print("\n[VALIDATION]")
    print(f"  Valid: {'✓ YES' if validation['is_valid'] else '✗ NO'}")
    print(f"  Is Dummy: {'⚠️  YES (PROBLEM!)' if validation['is_dummy'] else '✓ NO'}")
    for msg in validation['messages']:
        print(f"  {msg}")
    
    print("\n" + "="*70 + "\n")
