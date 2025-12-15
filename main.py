import heapq
import sys

DIST = 'dist'
TIME = 'time'
COST = 'cost'

CRITERIA_MAP = {'Д': DIST, 'В': TIME, 'С': COST}
OUTPUT_LABELS = {DIST: 'ДЛИНА', TIME: 'ВРЕМЯ', COST: 'СТОИМОСТЬ'}

def parse_input(filename):
    """
    Парсит файл формата [CITIES], [ROADS], [REQUESTS].
    Возвращает структуру графа roads и список запросов.
    """
    cities = {}
    cities_rev = {}
    # Структура графа:
    # {id_города: {id_соседа: {DIST: int, TIME: int, COST: int}}}
    roads = {}
    requests = []
    
    current_section = None
    
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line: continue
            
        if line.startswith('[') and line.endswith(']'):
            current_section = line
            continue
            
        if current_section == '[CITIES]':
            parts = line.split(':')
            cid = int(parts[0].strip())
            name = parts[1].strip()
            cities[cid] = name
            cities_rev[name] = cid
            
        elif current_section == '[ROADS]':
            # Формат: ID1-ID2: dist, time, cost
            parts_main = line.split(':')
            route_part = parts_main[0].strip()
            data_part = parts_main[1].strip()
            
            dash_index = route_part.find('-')
            id1 = int(route_part[:dash_index].strip())
            id2 = int(route_part[dash_index+1:].strip())
            
            params = [int(x.strip()) for x in data_part.split(',')]
            
            if id1 not in roads: roads[id1] = {}
            if id2 not in roads: roads[id2] = {}
            
            edge_data = {DIST: params[0], TIME: params[1], COST: params[2]}
            roads[id1][id2] = edge_data
            roads[id2][id1] = edge_data
            
        elif current_section == '[REQUESTS]':
            parts = line.split('|')
            route_str = parts[0].strip()
            priorities_str = parts[1].strip()
            
            city_from, city_to = [x.strip() for x in route_str.split('->')]
            p_clean = priorities_str.replace('(', '').replace(')', '')
            priorities = [x.strip() for x in p_clean.split(',')]
            
            requests.append({
                'from': city_from,
                'to': city_to,
                'priorities': priorities,
                'raw_priorities': priorities_str
            })
            
    return cities, cities_rev, roads, requests

def get_path_stats(path, roads):
    """Суммирует веса ребер (dist, time, cost) для заданного пути."""
    total_d, total_t, total_c = 0, 0, 0
    if not path or len(path) < 2:
        return 0, 0, 0
        
    for i in range(len(path) - 1):
        u, v = path[i], path[i+1]
        edge = roads[u][v]
        total_d += edge[DIST]
        total_t += edge[TIME]
        total_c += edge[COST]
        
    return {DIST: total_d, TIME: total_t, COST: total_c}

def dijkstra(start_id, end_id, roads, criterion):
    """
    Алгоритм Дейкстры.
    Ищет кратчайший путь от start_id до end_id, минимизируя параметр criterion.
    """
    # Очередь с приоритетом (min-heap): (накопленный_вес, текущий_узел)
    queue = [(0, start_id)]
    min_values = {start_id: 0}
    predecessors = {start_id: None} # Для восстановления пути
    visited = set()

    while queue:
        current_val, current_node = heapq.heappop(queue)
        
        if current_node == end_id:
            break
        
        if current_node in visited:
            continue
        visited.add(current_node)
        
        if current_node in roads:
            for neighbor, params in roads[current_node].items():
                weight = params[criterion]
                new_val = current_val + weight
                
                # Релаксация: если найден путь короче, обновляем значение и добавляем в очередь
                if neighbor not in min_values or new_val < min_values[neighbor]:
                    min_values[neighbor] = new_val
                    predecessors[neighbor] = current_node
                    heapq.heappush(queue, (new_val, neighbor))
    
    path = []
    curr = end_id
    if curr not in predecessors:
        return None
        
    while curr is not None:
        path.append(curr)
        curr = predecessors[curr]
    
    return path[::-1]

def format_result_line(prefix, path_ids, cities, stats):
    city_names = [cities[pid] for pid in path_ids]
    route_str = " -> ".join(city_names)
    params_str = f"Д={stats[DIST]}, В={stats[TIME]}, С={stats[COST]}"
    return f"{prefix}: {route_str} | {params_str}"

def solve():
    try:
        cities, cities_rev, roads, requests = parse_input('input.txt')
    except FileNotFoundError:
        print("Файл input.txt не найден!")
        return

    output_lines = []

    for req in requests:
        u_name = req['from']
        v_name = req['to']
        priorities_rus = req['priorities']
        
        try:
            u_id = cities_rev[u_name]
            v_id = cities_rev[v_name]
        except KeyError:
            output_lines.append(f"Ошибка: Город не найден.")
            continue

        # 1. Находим три независимых оптимальных пути
        path_d = dijkstra(u_id, v_id, roads, DIST)
        stats_d = get_path_stats(path_d, roads)
        
        path_t = dijkstra(u_id, v_id, roads, TIME)
        stats_t = get_path_stats(path_t, roads)
        
        path_c = dijkstra(u_id, v_id, roads, COST)
        stats_c = get_path_stats(path_c, roads)

        candidates = [
            (OUTPUT_LABELS[DIST], path_d, stats_d),
            (OUTPUT_LABELS[TIME], path_t, stats_t),
            (OUTPUT_LABELS[COST], path_c, stats_c)
        ]

        for label, path, stats in candidates:
            if path:
                output_lines.append(format_result_line(label, path, cities, stats))
            else:
                output_lines.append(f"{label}: Маршрут не найден")

        # 2. Выбор компромисса
        # Сортируем три найденных кандидата на основе списка приоритетов пользователя.
        p_keys = [CRITERIA_MAP[p] for p in priorities_rus]
        
        def compromise_sorter(item):
            stats = item[2]
            return (stats[p_keys[0]], stats[p_keys[1]], stats[p_keys[2]])

        valid_candidates = [c for c in candidates if c[1] is not None]
        
        if valid_candidates:
            # Берем лучший вариант из существующих трех
            best_candidate = sorted(valid_candidates, key=compromise_sorter)[0]
            output_lines.append(format_result_line("КОМПРОМИСС", best_candidate[1], cities, best_candidate[2]))
        else:
            output_lines.append("КОМПРОМИСС: Маршрут не найден")
            
    output_lines.append("")

    with open('output.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))

if __name__ == "__main__":
    solve()
