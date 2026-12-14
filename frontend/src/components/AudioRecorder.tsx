import React, { useState, useEffect, useRef } from 'react';
import { Mic, MicOff, AlertCircle, CheckCircle2, Loader2, Globe } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

interface AudioRecorderProps {
  onTranscript: (text: string) => void;
  className?: string;
}

export const AudioRecorder: React.FC<AudioRecorderProps> = ({ onTranscript, className = '' }) => {
  const { language, t } = useLanguage();
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [supported, setSupported] = useState(true);
  const [selectedLang, setSelectedLang] = useState<'kn-IN' | 'en-IN'>(language === 'kn' ? 'kn-IN' : 'en-IN');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [statusType, setStatusType] = useState<'info' | 'success' | 'error'>('info');

  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    // Keep speech recognition lang in sync if app language toggles
    setSelectedLang(language === 'kn' ? 'kn-IN' : 'en-IN');
  }, [language]);

  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setSupported(false);
    }
  }, []);

  const stopRecording = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch (e) {
        // ignore if already stopped
      }
    }
    setIsRecording(false);
  };

  const startRecording = () => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setStatusType('error');
      setStatusMessage('Speech recognition is not supported in this browser. Please type your description.');
      return;
    }

    setStatusMessage(null);

    try {
      const recognition = new SpeechRecognition();
      recognitionRef.current = recognition;
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = selectedLang;

      recognition.onstart = () => {
        setIsRecording(true);
        setIsProcessing(false);
        setStatusType('info');
        setStatusMessage(
          selectedLang === 'kn-IN'
            ? 'ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ (Listening in Kannada)...'
            : 'Speak now (Listening in English)...'
        );
      };

      recognition.onresult = (event: any) => {
        setIsProcessing(true);
        if (event.results && event.results[0] && event.results[0][0]) {
          const transcript = event.results[0][0].transcript;
          if (transcript && transcript.trim()) {
            onTranscript(transcript.trim());
            setStatusType('success');
            setStatusMessage(
              selectedLang === 'kn-IN'
                ? 'ಮಾತು ಯಶಸ್ವಿಯಾಗಿ ನಮೂದಿಸಲಾಗಿದೆ. ಪರಿಶೀಲಿಸಿ.'
                : 'Speech recognized and added to description. You can edit below.'
            );
          } else {
            setStatusType('error');
            setStatusMessage('No speech detected. Please speak clearly and try again.');
          }
        }
      };

      recognition.onerror = (event: any) => {
        setIsRecording(false);
        setIsProcessing(false);
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          setStatusType('error');
          setStatusMessage('Microphone access was denied. Please allow microphone permissions in your browser.');
        } else if (event.error === 'no-speech') {
          setStatusType('error');
          setStatusMessage('No speech was detected. Please try speaking again.');
        } else {
          setStatusType('error');
          setStatusMessage(`Speech recognition error (${event.error}). You can continue by typing.`);
        }
      };

      recognition.onend = () => {
        setIsRecording(false);
        setIsProcessing(false);
      };

      recognition.start();
    } catch (err: any) {
      setIsRecording(false);
      setIsProcessing(false);
      setStatusType('error');
      setStatusMessage('Could not initialize microphone. Please check browser permissions.');
    }
  };

  const handleToggle = () => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  };

  return (
    <div className={`space-y-2 ${className}`}>
      <div className="flex flex-wrap items-center gap-2">
        {/* Voice Trigger Button */}
        <button
          type="button"
          onClick={handleToggle}
          aria-label={isRecording ? 'Stop voice recording' : 'Start voice recording in Kannada or English'}
          className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs sm:text-sm font-bold transition-all shadow-sm ${
            isRecording
              ? 'bg-rose-600 text-white animate-pulse ring-4 ring-rose-200 shadow-rose-600/30'
              : isProcessing
              ? 'bg-amber-500 text-white'
              : 'bg-emerald-50 text-emerald-800 hover:bg-emerald-100 border border-emerald-300'
          }`}
          title="Voice input in English or Kannada"
        >
          {isRecording ? (
            <>
              <MicOff className="w-4 h-4" />
              <span>{selectedLang === 'kn-IN' ? 'ನಿಲ್ಲಿಸಿ (Stop)' : 'Stop Recording'}</span>
            </>
          ) : isProcessing ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Converting speech...</span>
            </>
          ) : (
            <>
              <Mic className="w-4 h-4 text-emerald-600" />
              <span>{language === 'kn' ? 'ಧ್ವನಿ ಮೂಲಕ ನಮೂದಿಸಿ' : 'Voice Input'}</span>
            </>
          )}
        </button>

        {/* Language selector for speech model */}
        <div className="flex items-center rounded-xl bg-slate-100 p-1 border border-slate-200 text-xs">
          <Globe className="w-3.5 h-3.5 text-slate-500 ml-1.5 mr-1" />
          <button
            type="button"
            onClick={() => setSelectedLang('kn-IN')}
            className={`px-2.5 py-1 rounded-lg font-bold transition-all ${
              selectedLang === 'kn-IN'
                ? 'bg-white text-emerald-800 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            ಕನ್ನಡ (kn-IN)
          </button>
          <button
            type="button"
            onClick={() => setSelectedLang('en-IN')}
            className={`px-2.5 py-1 rounded-lg font-bold transition-all ${
              selectedLang === 'en-IN'
                ? 'bg-white text-emerald-800 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            English (en-IN)
          </button>
        </div>
      </div>

      {/* Unsupported browser fallback notice */}
      {!supported && (
        <div className="flex items-center gap-1.5 text-xs text-slate-500 bg-slate-50 p-2.5 rounded-xl border border-slate-200">
          <AlertCircle className="w-4 h-4 text-slate-400 shrink-0" />
          <span>Speech recognition is not supported in this browser engine. Manual keyboard typing is fully enabled.</span>
        </div>
      )}

      {/* Helpful Status feedback message */}
      {statusMessage && (
        <div
          className={`flex items-start gap-2 p-2.5 rounded-xl text-xs font-medium animate-fadeIn ${
            statusType === 'error'
              ? 'bg-rose-50 text-rose-800 border border-rose-200'
              : statusType === 'success'
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-blue-50 text-blue-800 border border-blue-200'
          }`}
        >
          {statusType === 'error' ? (
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
          ) : statusType === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
          ) : (
            <Loader2 className="w-4 h-4 text-blue-600 shrink-0 mt-0.5 animate-spin" />
          )}
          <span>{statusMessage}</span>
        </div>
      )}
    </div>
  );
};
