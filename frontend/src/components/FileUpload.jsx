import React, { useRef } from 'react';

const FileUpload = ({ onUpload }) => {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      onUpload(file);
    }
  };

  return (
    <div className="flex items-center space-x-2 p-3 bg-green-50 rounded-xl border border-green-100 animate-in zoom-in-95 duration-200">
      <div className="w-8 h-8 bg-green-500 rounded-lg flex items-center justify-center">
        <span className="text-white text-xs">📄</span>
      </div>
      <div className="flex-1">
        <p className="text-xs font-bold text-green-700">CV / Resume Required</p>
        <p className="text-[10px] text-green-600">Please upload your PDF or docx file</p>
      </div>
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        className="hidden"
        accept=".pdf,.doc,.docx"
      />
      <button
        type="button"
        onClick={() => fileInputRef.current.click()}
        className="bg-white text-green-700 px-4 py-1.5 rounded-lg text-xs font-black border border-green-200 hover:bg-green-100 transition-colors shadow-sm"
      >
        UPLOAD
      </button>
    </div>
  );
};

export default FileUpload;
