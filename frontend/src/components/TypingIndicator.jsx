import React from 'react';

const TypingIndicator = () => {
  return (
    <div className="flex justify-start animate-in fade-in duration-300">
      <div className="bg-white border border-gray-100 rounded-2xl rounded-tl-none p-4 shadow-sm">
        <div className="flex space-x-1.5">
          <div className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
          <div className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
          <div className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
        </div>
      </div>
    </div>
  );
};

export default TypingIndicator;
