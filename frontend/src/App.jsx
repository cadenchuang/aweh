import { useState, useEffect } from "react";
import Welcome from "./components/Welcome";
import Onboarding from "./components/Onboarding";
import Chat from "./components/Chat";
import { loadProfile } from "./lib/profile";

export default function App() {
  const [screen, setScreen] = useState("loading");
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    const saved = loadProfile();
    if (saved && saved.email) {
      setProfile(saved);
      setScreen("chat");
    } else {
      setScreen("welcome");
    }
  }, []);

  if (screen === "loading") {
    return <div className="h-full bg-paper-50" />;
  }

  return (
    <div className="h-full bg-paper-50">
      {screen === "welcome" && <Welcome onGetStarted={() => setScreen("onboarding")} />}

      {screen === "onboarding" && (
        <Onboarding
          initial={profile}
          onComplete={(p) => {
            setProfile(p);
            setScreen("chat");
          }}
        />
      )}

      {screen === "chat" && profile && (
        <Chat profile={profile} onProfileChange={setProfile} />
      )}
    </div>
  );
}
