import { useState } from 'react';
import { LayoutDashboard, FileText, UploadCloud } from 'lucide-react';
import EmailForm from './components/EmailForm';
import BulkUpload from './components/BulkUpload';

function App() {
  const [activeTab, setActiveTab] = useState<'extract' | 'evaluate'>('extract');

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-900">

      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-blue-600 p-2 rounded-lg">
              <LayoutDashboard className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-700 to-blue-500">
              Shipment Extractor AI
            </h1>
          </div>
          <nav className="flex space-x-1">
            <button
              onClick={() => setActiveTab('extract')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2
                ${activeTab === 'extract' ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-50'}`}
            >
              <FileText className="w-4 h-4" />
              Single Extraction
            </button>
            <button
              onClick={() => setActiveTab('evaluate')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2
                ${activeTab === 'evaluate' ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-50'}`}
            >
              <UploadCloud className="w-4 h-4" />
              Bulk Evaluation
            </button>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="animate-in fade-in duration-500">
          {activeTab === 'extract' ? (
            <div className="space-y-6">
              <div className="mb-8">
                <h2 className="text-3xl font-bold text-slate-800">Email Extraction</h2>
                <p className="text-slate-500 mt-2">Paste shipment emails to automatically extract structured data including metrics, ports, and compliance flags.</p>
              </div>
              <EmailForm />
            </div>
          ) : (
            <div className="space-y-6">
              <div className="mb-8">
                <h2 className="text-3xl font-bold text-slate-800">Model Evaluation</h2>
                <p className="text-slate-500 mt-2">Upload ground truth datasets to benchmark the extraction model accuracy across key metrics.</p>
              </div>
              <BulkUpload />
            </div>
          )}
        </div>
      </main>

    </div>
  );
}

export default App;
