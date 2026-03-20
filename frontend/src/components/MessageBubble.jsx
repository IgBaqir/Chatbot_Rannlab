import React from 'react';

const MessageBubble = ({ message }) => {
  const isUser = message.role === 'user';

  const getBadgeColor = (intent) => {
    switch (intent) {
      case 'SERVICES': return 'bg-blue-100 text-blue-700 ring-1 ring-blue-200';
      case 'SERVICES_AI': return 'bg-purple-100 text-purple-700 ring-1 ring-purple-200';
      case 'CAREER': return 'bg-green-100 text-green-700 ring-1 ring-green-200';
      case 'CUSTOMER_ISSUE': return 'bg-orange-100 text-orange-700 ring-1 ring-orange-200';
      case 'EMPLOYEE': return 'bg-indigo-100 text-indigo-700 ring-1 ring-indigo-200';
      default: return 'bg-gray-100 text-gray-700 ring-1 ring-gray-200';
    }
  };

  const getLabel = (intent) => {
    if (intent === 'SERVICES_AI') return 'AI Services';
    if (intent === 'CUSTOMER_ISSUE') return 'Support';
    return intent?.charAt(0) + intent?.slice(1).toLowerCase();
  };

  // Format the message content - convert markdown-like syntax to HTML
  const formatContent = (content) => {
    if (!content) return '';

    let formatted = content;

    // Bold text: **text** -> <strong>text</strong>
    formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

    // Bullet points: - text or • text
    formatted = formatted.replace(/^[\s]*[-•]\s+(.+)$/gm, '<li>$1</li>');
    // Wrap consecutive <li> tags in <ul>
    formatted = formatted.replace(/(<li>.*<\/li>\n?)+/g, '<ul class="list-disc list-inside my-2 space-y-1">$&</ul>');

    // Line breaks
    formatted = formatted.replace(/\n\n/g, '<br /><br />');
    formatted = formatted.replace(/\n/g, '<br />');

    return formatted;
  };

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} group animate-in fade-in slide-in-from-bottom-2 duration-300`}>
      <div className={`max-w-[85%] rounded-2xl p-4 shadow-sm relative ${
        isUser
          ? 'bg-[#1A56DB] text-white rounded-tr-none'
          : 'bg-white text-gray-800 rounded-tl-none border border-gray-100'
      }`}>
        {!isUser && message.intent && (
          <div className={`text-[10px] font-bold uppercase tracking-wider mb-2 px-2 py-0.5 rounded-full inline-block ${getBadgeColor(message.intent)}`}>
            {getLabel(message.intent)}
          </div>
        )}

        <div
          className="text-sm leading-relaxed"
          dangerouslySetInnerHTML={{ __html: formatContent(message.content) }}
        />

        {message.ticket_id && (
          <div className="mt-4 p-4 bg-orange-50 rounded-xl border border-orange-100 flex items-center space-x-3">
            <div className="w-10 h-10 bg-orange-500 rounded-lg flex items-center justify-center">
              <span className="text-white text-xs font-bold">🎫</span>
            </div>
            <div>
              <p className="text-[10px] text-orange-600 font-bold uppercase tracking-tight">Support Ticket Raised</p>
              <p className="text-sm font-black text-orange-900">ID: #{message.ticket_id}</p>
            </div>
          </div>
        )}

        {message.cta && (
          <a
            href={`https://${message.cta}`}
            target="_blank"
            rel="noreferrer"
            className="mt-4 block w-full py-2.5 bg-purple-600 text-white text-center rounded-lg font-bold text-xs hover:bg-purple-700 transition-colors shadow-lg shadow-purple-200"
          >
            BOOK FREE AI DEMO
          </a>
        )}
      </div>
    </div>
  );
};

export default MessageBubble;
