import { useState } from 'react';
import './App.css';
import BookList from './BookList';

function App() {
  const [liveQuery, setLiveQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("javascript");

  return (
    <div>
      <h1>React Books</h1>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          setSubmittedQuery(liveQuery);
        }}
      >
        <label htmlFor="search-input">Search books</label>
        <input
          id="search-input"
          type="text"
          value={liveQuery}
          onChange={(event) => {
            setLiveQuery(event.target.value);
          }}
        />
        <button type="submit">Search</button>
      </form>
      
      <BookList query={submittedQuery} />
    </div>
  );
}

export default App;