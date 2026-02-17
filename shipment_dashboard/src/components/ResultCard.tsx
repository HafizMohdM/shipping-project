import * as React from 'react';
import { type ShipmentData } from '../types/shipment';
import { Download, AlertTriangle, CheckCircle, Package, Anchor, Scale, Box } from 'lucide-react';
import { cn } from '../lib/utils';

interface ResultCardProps {
    data: ShipmentData;
}

const ResultCard: React.FC<ResultCardProps> = ({ data }) => {
    const downloadJSON = () => {
        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(data, null, 2));
        const downloadAnchorNode = document.createElement('a');
        downloadAnchorNode.setAttribute("href", dataStr);
        downloadAnchorNode.setAttribute("download", "shipment_data.json");
        document.body.appendChild(downloadAnchorNode);
        downloadAnchorNode.click();
        downloadAnchorNode.remove();
    };

    return (
        <div className="bg-white rounded-xl shadow-lg border border-gray-100 overflow-hidden transition-all duration-300 hover:shadow-xl">
            <div className="bg-slate-50 p-4 border-b border-gray-100 flex justify-between items-center">
                <h3 className="font-semibold text-slate-700 flex items-center gap-2">
                    <Package className="w-5 h-5 text-blue-600" />
                    Extraction Result
                </h3>
                <div className="flex gap-2">
                    <span className={cn(
                        "px-3 py-1 rounded-full text-xs font-bold flex items-center gap-1",
                        data.product_line === 'Import' ? "bg-blue-100 text-blue-700" : (data.product_line ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-700")
                    )}>
                        {data.product_line || 'Unknown'}
                    </span>
                    <button
                        onClick={downloadJSON}
                        className="text-slate-500 hover:text-blue-600 transition-colors p-1"
                        title="Download JSON"
                    >
                        <Download className="w-5 h-5" />
                    </button>
                </div>
            </div>

            <div className="p-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {/* Ports */}
                <div className="space-y-4 col-span-1 md:col-span-2 lg:col-span-3 grid grid-cols-2 gap-4 bg-slate-50 p-4 rounded-lg border border-gray-100">
                    <div>
                        <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1 mb-1">
                            <Anchor className="w-3 h-3" /> Origin
                        </label>
                        <div className="text-lg font-bold text-slate-800">
                            {data.origin_port_code || <span className="text-red-400">Missing</span>}
                        </div>
                        <div className="text-xs text-slate-500 truncate" title={data.raw.origin_port_name_raw || ''}>
                            Raw: {data.raw.origin_port_name_raw || 'N/A'}
                        </div>
                    </div>
                    <div className="text-right">
                        <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1 mb-1 justify-end">
                            <Anchor className="w-3 h-3" /> Destination
                        </label>
                        <div className="text-lg font-bold text-slate-800">
                            {data.destination_port_code || <span className="text-red-400">Missing</span>}
                        </div>
                        <div className="text-xs text-slate-500 truncate" title={data.raw.destination_port_name_raw || ''}>
                            Raw: {data.raw.destination_port_name_raw || 'N/A'}
                        </div>
                    </div>
                </div>

                {/* Cargo Details */}
                <div className="p-4 bg-white rounded-lg border border-gray-100 shadow-sm">
                    <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1 mb-1">
                        <Scale className="w-3 h-3" /> Weight
                    </label>
                    <div className="text-xl font-bold text-slate-800">
                        {data.cargo_weight_kg ? `${data.cargo_weight_kg.toLocaleString()} kg` : <span className="text-gray-300">-</span>}
                    </div>
                </div>

                <div className="p-4 bg-white rounded-lg border border-gray-100 shadow-sm">
                    <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1 mb-1">
                        <Box className="w-3 h-3" /> Volume
                    </label>
                    <div className="text-xl font-bold text-slate-800">
                        {data.cargo_cbm ? `${data.cargo_cbm} CBM` : <span className="text-gray-300">-</span>}
                    </div>
                </div>

                <div className="p-4 bg-white rounded-lg border border-gray-100 shadow-sm">
                    <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1 mb-1">
                        Incoterm
                    </label>
                    <div className="text-xl font-bold text-slate-800">
                        {data.incoterm || <span className="text-gray-300">-</span>}
                    </div>
                </div>

                {/* Dangerous Goods Monitor */}
                <div className={cn(
                    "col-span-1 md:col-span-2 lg:col-span-3 p-3 rounded-lg flex items-center justify-between border",
                    data.is_dangerous ? "bg-red-50 border-red-200 text-red-700" : "bg-green-50 border-green-200 text-green-700"
                )}>
                    <div className="flex items-center gap-3">
                        {data.is_dangerous ? <AlertTriangle className="w-6 h-6" /> : <CheckCircle className="w-6 h-6" />}
                        <div>
                            <span className="font-bold block">{data.is_dangerous ? "DANGEROUS GOODS DETECTED" : "Standard Cargo"}</span>
                            <span className="text-xs opacity-80">{data.is_dangerous ? "Handle with extreme care. Verify UN Number." : "No hazardous materials detected."}</span>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    );
};

export default ResultCard;
