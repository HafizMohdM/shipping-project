import json
import collections

GROUND_TRUTH_FILE = "ground_truth.json"
OUTPUT_FILE = "output.json"

def load_json(filepath):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"File not found: {filepath}")
        return []

def normalize_string(s):
    if s is None:
        return None
    return str(s).strip().lower()

def compare_values(val1, val2, val_type):
    # Null handling: null only equals null
    if val1 is None and val2 is None:
        return True
    if val1 is None or val2 is None:
        return False
        
    if val_type == "float":
        try:
            return round(float(val1), 2) == round(float(val2), 2)
        except ValueError:
            return False
    elif val_type == "bool":
        return bool(val1) == bool(val2)
    else: # string
        return normalize_string(val1) == normalize_string(val2)

def evaluate():
    ground_truth = load_json(GROUND_TRUTH_FILE)
    predictions = load_json(OUTPUT_FILE)
    
    if not ground_truth or not predictions:
        print("Error: Missing data for evaluation.")
        return

    pred_map = {item["id"]: item for item in predictions}
    
    metrics = collections.defaultdict(lambda: {"correct": 0, "total": 0})
    fields_to_evaluate = [
        ("product_line", "string"),
        ("origin_port_code", "string"),
        ("destination_port_code", "string"),
        ("incoterm", "string"),
        ("cargo_weight_kg", "float"),
        ("cargo_cbm", "float"),
        ("is_dangerous", "bool")
    ]
    
    total_fields = 0
    total_correct = 0
    
    for gt_item in ground_truth:
        email_id = gt_item["id"]
        pred_item = pred_map.get(email_id)
        
        if not pred_item:
            print(f"Missing prediction for {email_id}")
            continue
            
        for field, dtype in fields_to_evaluate:
            gt_val = gt_item.get(field)
            pred_val = pred_item.get(field)
            
            is_correct = compare_values(gt_val, pred_val, dtype)
            
            metrics[field]["total"] += 1
            total_fields += 1
            if is_correct:
                metrics[field]["correct"] += 1
                total_correct += 1

    print("\n--- Evaluation Metrics ---")
    for field, counts in metrics.items():
        accuracy = (counts["correct"] / counts["total"]) * 100 if counts["total"] > 0 else 0
        print(f"{field}: {accuracy:.2f}% ({counts['correct']}/{counts['total']})")
        
    overall_acc = (total_correct / total_fields) * 100 if total_fields > 0 else 0
    print(f"\nOverall Accuracy: {overall_acc:.2f}%")

if __name__ == "__main__":
    evaluate()
