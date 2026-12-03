import { useState } from "react";
import RsvpForm from "./RsvpForm";
import RsvpList from "./RsvpList";

function App() {
  const [rsvps, setRsvps] = useState([]);

  function handleAddRsvp(formData) {
    const newRsvp = {
      id: Date.now(), // simple stable key
      ...formData,
    };

    setRsvps(prev => [...prev, newRsvp]);
  }

  return (
    <div className="app">
      <h1>Event RSVP</h1>

      <div className="layout">
        <RsvpForm onAddRsvp={handleAddRsvp} />
        <RsvpList rsvps={rsvps} />
      </div>
    </div>
  );
}

export default App;