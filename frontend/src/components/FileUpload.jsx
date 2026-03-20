import React, { useRef } from 'react';

const FileUpload = ({ onUpload, isUploading }) => {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file && !isUploading) {
      onUpload(file);
    }
  };

  return (
    <div className="flex items-center space-x-2 p-3 bg-green-50 rounded-xl border border-green-100 animate-in zoom-in-95 duration-200">
      <div className="w-8 h-8 bg-green-500 rounded-lg flex items-center justify-center">
        {isUploading ? (
          <svg className="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
        ) : (
          <span className="text-white text-xs">📄</span>
        )}
      </div>
      <div className="flex-1">
        <p className="text-xs font-bold text-green-700">
          {isUploading ? 'Uploading & Analyzing...' : 'CV / Resume Required'}
        </p>
        <p className="text-[10px] text-green-600">
          {isUploading ? 'Please wait while we process your file' : 'Please upload your PDF or docx file'}
        </p>
      </div>
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        className="hidden"
        accept=".pdf,.doc,.docx"
        disabled={isUploading}
      />
      <button
        type="button"
        onClick={() => fileInputRef.current && !isUploading && fileInputRef.current.click()}
        disabled={isUploading}
        className={`px-4 py-1.5 rounded-lg text-xs font-black border transition-all shadow-sm ${
          isUploading
            ? 'bg-gray-100 text-gray-400 border-gray-200 cursor-not-allowed'
            : 'bg-white text-green-700 border-green-200 hover:bg-green-100'
        }`}
      >
        {isUploading ? 'UPLOADING...' : 'UPLOAD'}
      </button>
    </div>
  );
};

export default FileUpload;
