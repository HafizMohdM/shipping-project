export interface ShipmentData {
    incoterm: string | null;
    origin_port_code: string | null;
    destination_port_code: string | null;
    cargo_weight_kg: number | null;
    cargo_cbm: number | null;
    product_line: string | null;
    is_dangerous: boolean;
    raw: {
        origin_port_name_raw: string | null;
        destination_port_name_raw: string | null;
        cargo_weight_kg: string | null;
        cargo_cbm: string | null;
        incoterm: string | null;
        is_dangerous: boolean;
    };
}

export interface EvaluationMetrics {
    product_line: number;
    origin_port_code: number;
    destination_port_code: number;
    incoterm: number;
    cargo_weight_kg: number;
    cargo_cbm: number;
    is_dangerous: number;
    overall: number;
}
