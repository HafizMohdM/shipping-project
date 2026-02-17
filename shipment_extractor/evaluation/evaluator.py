import json
from shipment_extractor.config.settings import settings
from shipment_extractor.utils.logger import setup_logger

logger = setup_logger(__name__)

def calculate_metrics(predictions: list, ground_truth: list) -> dict:
    """
    Calculates accuracy metrics.
    """
    # Convert to maps
    pred_map = {item['id']: item for item in predictions}
    gt_map = {item['id']: item for item in ground_truth}
    
    metrics = {
        "product_line": {"correct": 0, "total": 0, "accuracy": 0.0},
        "origin_port_code": {"correct": 0, "total": 0, "accuracy": 0.0},
        "destination_port_code": {"correct": 0, "total": 0, "accuracy": 0.0},
        "incoterm": {"correct": 0, "total": 0, "accuracy": 0.0},
        "cargo_weight_kg": {"correct": 0, "total": 0, "accuracy": 0.0},
        "cargo_cbm": {"correct": 0, "total": 0, "accuracy": 0.0},
        "is_dangerous": {"correct": 0, "total": 0, "accuracy": 0.0}
    }
    
    total = len(gt_map)
    if total == 0:
        return {"overall_accuracy": 0.0}

    for email_id, gt in gt_map.items():
        pred = pred_map.get(email_id)
        if not pred:
            continue
            
        def check_field(field_name, tolerance=None):
            p_val = pred.get(field_name)
            g_val = gt.get(field_name)
            
            is_match = False
            if tolerance and p_val is not None and g_val is not None:
                try:
                    if abs(float(p_val) - float(g_val)) < tolerance:
                         is_match = True
                except:
                    pass
            elif p_val == g_val:
                is_match = True
            
            metrics[field_name]["total"] += 1
            if is_match:
                metrics[field_name]["correct"] += 1

        check_field("product_line")
        check_field("origin_port_code")
        check_field("destination_port_code")
        check_field("incoterm")
        check_field("cargo_weight_kg", tolerance=1.0)
        check_field("cargo_cbm", tolerance=0.1)
        check_field("is_dangerous")

    # Calculate percentages
    overall_sum = 0
    for key in metrics:
        count = metrics[key]["correct"]
        metrics[key]["accuracy"] = (count / total) * 100
        overall_sum += metrics[key]["accuracy"]
        
    metrics["overall_accuracy"] = overall_sum / len(metrics)
    return metrics


def evaluate():
    logger.info("Starting Evaluation")
    
    try:
        with open(settings.OUTPUT_FILE, 'r', encoding='utf-8') as f:
            predictions = json.load(f)
        
        # Adjust path if ground truth is elsewhere, currently assuming root/ground_truth.json
        gt_path = settings.ROOT_DIR / "ground_truth.json"
        with open(gt_path, 'r', encoding='utf-8') as f:
            ground_truth = json.load(f)
            
        metrics = calculate_metrics(predictions, ground_truth)
        
        print("\n--- Evaluation Metrics ---")
        for field, data in metrics.items():
            if field == "overall_accuracy":
                continue
            print(f"{field}: {data['accuracy']:.2f}%")
            
        print(f"\nOverall Accuracy: {metrics['overall_accuracy']:.2f}%")
            
    except Exception as e:
        logger.critical(f"Failed to evaluation: {e}")
        return

if __name__ == "__main__":
    evaluate()
