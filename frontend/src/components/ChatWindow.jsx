import React, { useState, useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble';
import TypingIndicator from './TypingIndicator';
import FileUpload from './FileUpload';
import { sendMessage, uploadFile } from '../api';

const domainConfig = {
  services: {
    icon: '🛍️',
    title: 'Services Assistant',
    firstMessage: "Hi! I'm Rannlab's AI Assistant. I can tell you about our products, pricing and AI solutions. What would you like to know?",
  },
  career: {
    icon: '💼',
    title: 'Career Assistant',
    firstMessage: "Welcome to Rannlab! I'll be guiding you through our hiring process. To get started, could you tell me which role you're interested in?",
  },
  customer_issue: {
    icon: '🎧',
    title: 'Support Assistant',
    firstMessage: "Hello! I'm here to help resolve your issue. Could you describe the problem you're facing?",
  },
  employee: {
    icon: '👤',
    title: 'Employee Assistant',
    firstMessage: "Hey! Welcome to the Rannlab Employee Portal. What can I help you with today?", // Name will be injected later
  },
};

const ChatWindow = ({ sessionId, userToken, domain, onBack }) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    const config = domainConfig[domain];
    let firstMessage = config.firstMessage;

    if (domain === 'employee' && userToken) {
      try {
        const payload = JSON.parse(atob(userToken.split('.')[1]));
        firstMessage = `Hey ${payload.name}! Welcome to the Rannlab Employee Portal. What can I help you with today?`;
      } catch (e) { /* Use default message */ }
    }

    setMessages([{ role: 'assistant', content: firstMessage, intent: domain }]);
  }, [domain, userToken]);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMsg = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setIsLoading(true);

    try {
      const response = await sendMessage(userMsg, sessionId, domain, userToken);
      const { reply, ...rest } = response;
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: reply, 
        ...rest
      }]);
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', content: "Sorry, I encountered an error. Please try again.", intent: 'ERROR' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const config = domainConfig[domain];

  return (
    <div className="w-full h-full bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col border border-gray-100">
      <header className="bg-[#1A56DB] text-white p-4 flex justify-between items-center shadow-md z-10">
        <div className="flex items-center space-x-3">
          <button onClick={onBack} className="text-white hover:bg-white/10 p-2 rounded-full transition-all">
            &larr;
          </button>
          <div className="text-2xl">{config.icon}</div>
          <div>
            <h1 className="text-lg font-bold tracking-tight">{config.title}</h1>
          </div>
        </div>
      </header>
      <div className="flex-1 flex flex-col overflow-hidden bg-[#F8FAFC]">
        <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-thin scrollbar-thumb-gray-200 scrollbar-track-transparent">
          {messages.map((msg, idx) => (
            <MessageBubble key={idx} message={msg} />
          ))}
          {isLoading && <TypingIndicator />}
          <div ref={scrollRef} />
        </div>

        <div className="p-4 bg-white border-t border-gray-100 shadow-lg">
          {domain === 'career' && (
            <div className="mb-4">
              <FileUpload onUpload={async (file) => {
                setIsLoading(true);
                try {
                  const response = await uploadFile(file, sessionId);
                  setMessages(prev => [...prev, { role: 'user', content: `Uploaded CV: ${file.name}` }]);
                  setMessages(prev => [...prev, { 
                    role: 'assistant', 
                    content: response.reply, 
                    intent: response.intent 
                  }]);
                } catch (error) {
                  setMessages(prev => [...prev, { role: 'assistant', content: "Failed to upload and parse PDF. Please try pasting your summary.", intent: 'ERROR' }]);
                } finally {
                  setIsLoading(false);
                }
              }} />
            </div>
          )}
          <form onSubmit={handleSend} className="flex space-x-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your message..."
              className="flex-1 p-3.5 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#1A56DB] focus:border-transparent bg-gray-50 transition-all text-sm"
            />
            <button
              type="submit"
              disabled={isLoading}
              className="bg-[#1A56DB] text-white px-6 py-3.5 rounded-xl font-bold hover:bg-blue-700 disabled:opacity-50 transition-all shadow-md active:scale-95"
            >
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};


export default ChatWindow;
