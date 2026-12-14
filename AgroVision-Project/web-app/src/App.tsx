import { Routes, Route } from "react-router-dom";
import { AuthProvider } from "./lib/AuthContext";
import { LanguageProvider } from "./lib/LanguageContext";
import { VoiceAgentProvider } from "./lib/VoiceAgentContext";
import VoiceAgent from "./components/VoiceAgent";
import Home from "./pages/Home";
import Architecture from "./pages/Architecture";
import SignIn from "./pages/SignIn";
import SignUp from "./pages/SignUp";

function App() {
  return (
    <LanguageProvider>
      <VoiceAgentProvider>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/architecture" element={<Architecture />} />
            <Route path="/signin" element={<SignIn />} />
            <Route path="/signup" element={<SignUp />} />
          </Routes>
          <VoiceAgent />
        </AuthProvider>
      </VoiceAgentProvider>
    </LanguageProvider>
  );
}

export default App;
