import * as React from 'react';
import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { evaluateFile } from '../services/api';
import { type EvaluationMetrics } from '../types/shipment';
import { UploadCloud, Loader2 } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

const BulkUpload: React.FC = () => {
    const [metrics, setMetrics] = useState<EvaluationMetrics | null>(null);
    const [loading, setLoading] = useState(false);
    const [uploadError, setUploadError] = useState<string | null>(null);

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        if (acceptedFiles.length === 0) return;

        setLoading(true);
        setUploadError(null);
        setMetrics(null);

        try {
            const data = await evaluateFile(acceptedFiles[0]);
            setMetrics(data);
        } catch (err: any) {
            setUploadError('Evaluation failed. Ensure JSON format matches requirements.');
        } finally {
            setLoading(false);
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: { 'application/json': ['.json'] },
        maxFiles: 1
    });

    const chartData = metrics ? Object.entries(metrics)
        .filter(([key]) => key !== 'overall')
        .map(([key, value]) => ({
            name: key.replace(/_/g, ' '),
            accuracy: value,
            fill: value > 80 ? '#22c55e' : (value > 60 ? '#eab308' : '#ef4444')
        })) : [];

    return (
        <div className="space-y-8">
            <div
                {...getRootProps()}
                className={`border-3 border-dashed rounded-xl p-12 text-center cursor-pointer transition-all duration-300 
        ${isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-slate-50'}`}
            >
                <input {...getInputProps()} />

                {loading ? (
                    <div className="flex flex-col items-center">
                        <Loader2 className="w-12 h-12 text-blue-500 animate-spin mb-4" />
                        <p className="text-slate-600 font-medium">Running Evaluation on Test Set...</p>
                    </div>
                ) : (
                    <>
                        <div className="w-20 h-20 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center mx-auto mb-6">
                            <UploadCloud className="w-10 h-10" />
                        </div>
                        <h3 className="text-xl font-semibold text-slate-700 mb-2">
                            {isDragActive ? "Drop the JSON file here..." : "Drag & Drop Bulk JSON"}
                        </h3>
                        <p className="text-slate-500 max-w-md mx-auto">
                            Upload your `output.json` or any dataset to run the automated evaluation against ground truth.
                        </p>
                        <div className="mt-6 inline-block px-4 py-2 bg-white border border-gray-200 rounded-lg text-sm text-slate-500 shadow-sm font-mono">
                            result.json
                        </div>
                    </>
                )}
            </div>

            {uploadError && (
                <div className="p-4 bg-red-50 text-red-600 rounded-lg text-center font-medium border border-red-100">
                    {uploadError}
                </div>
            )}

            {metrics && (
                <div className="animate-in fade-in slide-in-from-bottom-5 duration-700 space-y-8">
                    {/* Overall Score */}
                    <div className="bg-gradient-to-r from-slate-900 to-slate-800 rounded-xl p-8 text-white shadow-xl flex flex-col md:flex-row justify-between items-center">
                        <div>
                            <h2 className="text-2xl font-bold mb-2">Global Accuracy Score</h2>
                            <p className="text-slate-400">Weighted average across all evaluation metrics.</p>
                        </div>
                        <div className="flex items-center gap-4 mt-6 md:mt-0">
                            <div className="text-5xl font-black text-transparent bg-clip-text bg-gradient-to-b from-blue-300 to-blue-500">
                                {metrics.overall.toFixed(2)}%
                            </div>
                        </div>
                    </div>

                    {/* Metrics Chart */}
                    <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm h-[400px]">
                        <h3 className="text-lg font-bold text-slate-800 mb-6">Field-Level Performance</h3>
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 30, left: 100, bottom: 5 }}>
                                <XAxis type="number" domain={[0, 100]} />
                                <YAxis dataKey="name" type="category" fontSize={12} width={100} tick={{ fill: '#64748b' }} />
                                <Tooltip
                                    contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                                    formatter={(value: number | undefined) => [value ? `${value.toFixed(2)}%` : '0%', 'Accuracy']}
                                />
                                <Bar dataKey="accuracy" barSize={20} radius={[0, 4, 4, 0]}>
                                    {
                                        chartData.map((entry, index) => (
                                            <Cell key={`cell-${index}`} fill={entry.fill} />
                                        ))
                                    }
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>

                </div>
            )}
        </div>
    );
};

export default BulkUpload;
