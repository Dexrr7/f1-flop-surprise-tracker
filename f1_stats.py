import requests
from tabulate import tabulate

# --- SETTINGS ---
DNF_VALUE = 21
BASE_URL = "http://api.jolpi.ca/ergast/f1" 

# --- ROOKIE DATA (Arvid Lindblad - FEATURE RACES ONLY) ---
ROOKIE_DATA = {
    'LIN': [9, 4, 6]  
}

def round_half_up(n):
    return int(n + 0.5)

def fetch_races_for_year(year):
    try:
        resp = requests.get(f"{BASE_URL}/{year}.json", timeout=5).json()
        races = resp['MRData']['RaceTable']['Races']
        
        completed_races = []
        if not races: return []
        current_round = int(races[-1]['round'])
        
        while current_round > 0:
            url = f"{BASE_URL}/{year}/{current_round}/results.json"
            try:
                r_resp = requests.get(url, timeout=2).json()
                if r_resp['MRData']['RaceTable']['Races']:
                    race_data = r_resp['MRData']['RaceTable']['Races'][0]
                    completed_races.append(race_data)
            except:
                pass
            
            if len(completed_races) >= 3: break
            current_round -= 1
            
        return completed_races 
    except Exception as e:
        return []

def get_f1_data():
    print("🏎️  Fetching race data (Lindblad + Raw Stats Edition)...")
    
    races_2026 = fetch_races_for_year(2026)
    races_2025 = []
    if len(races_2026) < 3:
        print(f"   > Early season detected. Backfilling with 2025 data...")
        races_2025 = fetch_races_for_year(2025)
    
    all_races = races_2026 + races_2025
    recent_races = all_races[:3] 
    
    if not recent_races:
        print("❌ No data found.")
        return

    recent_races.reverse() 
    
    base_weights = [1, 2, 3] 
    if len(recent_races) == 2: base_weights = [2, 3]
    if len(recent_races) == 1: base_weights = [3]

    print(f"\nAnalyzing: {' -> '.join([r['raceName'] for r in recent_races])}")

    driver_stats = {}
    for idx, race in enumerate(recent_races):
        weight = base_weights[idx]
        for result in race['Results']:
            code = result['Driver']['code']
            pos = int(result['positionText']) if result['positionText'].isnumeric() else DNF_VALUE
            
            if code not in driver_stats: driver_stats[code] = []
            driver_stats[code].append({'pos': pos, 'weight': weight})

    table_data = []
    all_drivers = set(driver_stats.keys()) | set(ROOKIE_DATA.keys())
    
    for driver in all_drivers:
        real_results = driver_stats.get(driver, [])
        results_needed = 3 - len(real_results)
        
        if results_needed > 0 and driver in ROOKIE_DATA:
            manual_scores = ROOKIE_DATA[driver] 
            real_positions = [r['pos'] for r in real_results]
            
            if results_needed == 3:
                combined = [manual_scores[2], manual_scores[1], manual_scores[0]]
            elif results_needed == 2:
                combined = [manual_scores[1], manual_scores[0], real_positions[0]]
            elif results_needed == 1:
                combined = [manual_scores[0], real_positions[0], real_positions[1]]
            else:
                combined = real_positions[-3:]

            w_avg = ((combined[0]*1) + (combined[1]*2) + (combined[2]*3)) / 6
            pos_history_str = " - ".join([str(p) for p in combined]) + " (R)"
            
        else:
            if not real_results: continue
            
            score_sum = 0
            weight_sum = 0
            p_hist = []
            for r in real_results:
                score_sum += r['pos'] * r['weight']
                weight_sum += r['weight']
                p_hist.append(str(r['pos']))
            
            if weight_sum == 0: continue
            w_avg = score_sum / weight_sum
            pos_history_str = " - ".join(p_hist)

        raw_surprise = w_avg * 0.70
        raw_flop = w_avg * 1.30
        
        surprise_target = round_half_up(raw_surprise)
        flop_target = round_half_up(raw_flop)
        
        if surprise_target < 1: surprise_target = 1
        if flop_target > DNF_VALUE: flop_target = DNF_VALUE

        table_data.append([
            driver,
            pos_history_str, 
            f"{w_avg:.2f}",
            f"{raw_surprise:.2f}",
            f"P{surprise_target} or ^", 
            f"{raw_flop:.2f}",
            f"P{flop_target} or v"      
        ])

    table_data.sort(key=lambda x: float(x[2]))
    print("\n" + tabulate(table_data, headers=["Driver", "Last 3", "W.Avg", "Raw Surp", "SURPRISE", "Raw Flop", "FLOP"], tablefmt="heavy_grid"))

if __name__ == "__main__":
    get_f1_data()