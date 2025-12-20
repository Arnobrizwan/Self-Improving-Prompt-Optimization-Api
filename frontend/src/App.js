import React, { useState } from 'react';
import './App.css';
import PromptList from './components/PromptList';
import PromptDetail from './components/PromptDetail';
import CreatePrompt from './components/CreatePrompt';

function App() {
  const [currentView, setCurrentView] = useState('prompts');
  const [selectedPrompt, setSelectedPrompt] = useState(null);

  return (
    <div className="app">
      <header className="app-header">
        <h1>🚀 Self-Improving Prompt Optimization API</h1>
        <nav>
          <button 
            className={currentView === 'prompts' ? 'active' : ''}
            onClick={() => { setCurrentView('prompts'); setSelectedPrompt(null); }}
          >
            Prompts
          </button>
          <button 
            className={currentView === 'create' ? 'active' : ''}
            onClick={() => setCurrentView('create')}
          >
            Create Prompt
          </button>
        </nav>
      </header>

      <main className="app-main">
        {currentView === 'prompts' && (
          selectedPrompt ? (
            <PromptDetail 
              prompt={selectedPrompt} 
              onBack={() => setSelectedPrompt(null)}
              onSelectPrompt={setSelectedPrompt}
            />
          ) : (
            <PromptList onSelectPrompt={(p) => { setSelectedPrompt(p); setCurrentView('prompts'); }} />
          )
        )}
        {currentView === 'create' && (
          <CreatePrompt onCreated={(p) => { setSelectedPrompt(p); setCurrentView('prompts'); }} />
        )}
      </main>
    </div>
  );
}

export default App;

