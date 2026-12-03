function RsvpList({ rsvps }) {
  return (
    <section>
      <h2>RSVP List</h2>

      {rsvps.length === 0 ? (
        <p>No RSVPs yet.</p>
      ) : (
        <ul>
          {rsvps.map(rsvp => (
            <li key={rsvp.id}>
              <strong>{rsvp.name}</strong> – {rsvp.attending === "yes" ? "Attending" : "Not attending"}
              {rsvp.message && <div>{rsvp.message}</div>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default RsvpList;