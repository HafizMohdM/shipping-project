import * as React from 'react';
import { useState } from 'react';
import { extractEmail } from '../services/api';
import { type ShipmentData } from '../types/shipment';
import { Loader2, Send, Save, ArrowRight, AlertTriangle } from 'lucide-react';
import ResultCard from './ResultCard';

const EmailForm: React.FC = () => {
    const [formData, setFormData] = useState({
        subject: '',
        body: '',
        sender_email: '',
        to_emails: '',
        cc_emails: ''
    });
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [result, setResult] = useState<ShipmentData | null>(null);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
    };

    const handleFillSample = () => {
        setFormData({
            subject: "Urgent: LCL Shanghai to Chennai",
            body: "Please quote for 2.5 CBM, 850 kg shipment. 5 packages. Ready date tomorrow. Need pickup from factory.\n\nBest Regards,\nJohn Doe",
            sender_email: "supplier@china-factory.cn",
            to_emails: "logistics@mycompany.com",
            cc_emails: "manager@mycompany.com"
        });
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError(null);
        setResult(null);

        try {
            const data = await extractEmail(formData);
            setResult(data);
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Extraction failed. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
            {/* Input Section */}
            <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-200">
                <div className="flex justify-between items-center mb-6">
                    <h2 className="text-2xl font-bold text-slate-800">Email Extraction</h2>
                    <button onClick={handleFillSample} className="text-sm text-blue-600 hover:text-blue-800 font-medium">
                        Fill Sample Data
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-5">

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                        <div className="group">
                            <label className="block text-sm font-medium text-slate-600 mb-1 group-focus-within:text-blue-600 transition-colors">Sender Email</label>
                            <input
                                name="sender_email"
                                value={formData.sender_email}
                                onChange={handleChange}
                                className="w-full px-4 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-100 focus:border-blue-400 outline-none transition-all"
                                placeholder="sender@example.com"
                                required
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-slate-600 mb-1">To Email</label>
                            <input
                                name="to_emails"
                                value={formData.to_emails}
                                onChange={handleChange}
                                className="w-full px-4 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-100 focus:border-blue-400 outline-none transition-all"
                                placeholder="receiver@example.com"
                                required
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-600 mb-1">CC Email</label>
                        <input
                            name="cc_emails"
                            value={formData.cc_emails}
                            onChange={handleChange}
                            className="w-full px-4 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-100 focus:border-blue-400 outline-none transition-all"
                            placeholder="cc@example.com"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-600 mb-1">Subject</label>
                        <input
                            name="subject"
                            value={formData.subject}
                            onChange={handleChange}
                            className="w-full px-4 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-100 focus:border-blue-400 outline-none transition-all font-medium"
                            placeholder="Shipment Subject..."
                            required
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-600 mb-1">Email Body</label>
                        <textarea
                            name="body"
                            value={formData.body}
                            onChange={handleChange}
                            className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-100 focus:border-blue-400 outline-none transition-all min-h-[150px]"
                            placeholder="Paste email content here..."
                            required
                        />
                    </div>

                    {error && (
                        <div className="bg-red-50 text-red-600 p-3 rounded-lg text-sm border border-red-100 flex items-center gap-2">
                            <AlertTriangle className="w-4 h-4" />
                            {error}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-6 rounded-lg transition-colors flex justify-center items-center gap-2 shadow-md hover:shadow-lg disabled:opacity-70 disabled:cursor-not-allowed"
                    >
                        {loading ? <Loader2 className="animate-spin" /> : <Send className="w-5 h-5" />}
                        {loading ? 'Processing...' : 'Extract Data'}
                    </button>
                </form>
            </div>

            {/* Results Section */}
            <div className="space-y-6">
                {result ? (
                    <div className="animate-in fade-in slide-in-from-bottom-5 duration-500">
                        <h2 className="text-xl font-semibold text-slate-700 mb-4 flex items-center gap-2">
                            <ArrowRight className="w-5 h-5 text-green-500" />
                            Extraction Complete
                        </h2>
                        <ResultCard data={result} />
                    </div>
                ) : (
                    <div className="h-full flex flex-col justify-center items-center text-slate-400 border-2 border-dashed border-slate-200 rounded-xl bg-slate-50/50 p-12 text-center min-h-[400px]">
                        <div className="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mb-4">
                            <Save className="w-8 h-8 text-slate-300" />
                        </div>
                        <h3 className="text-lg font-medium text-slate-500">Ready to Extract</h3>
                        <p className="max-w-xs mt-2">Fill in the email details on the left and hit extract to see the AI magic happens.</p>
                    </div>
                )}
            </div>
        </div>
    );
};

export default EmailForm;
