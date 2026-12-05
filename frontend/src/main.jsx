import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import './context/LanguageContext';
import './index.css';
import App from './App';
import { AuthProvider } from './context/AuthContext';
import { UIProvider } from './context/UIContext';
import { ErrorBoundary } from './components/UI';

document.title = `${import.meta.env.VITE_APP_NAME || 'ScamShield AI'} | Check Before You Trust.`;

ReactDOM.createRoot(document.getElementById('root')).render(<React.StrictMode><BrowserRouter><MotionConfig reducedMotion="user"><ErrorBoundary><UIProvider><AuthProvider><App /></AuthProvider></UIProvider></ErrorBoundary></MotionConfig></BrowserRouter></React.StrictMode>);
