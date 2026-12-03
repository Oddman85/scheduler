import { useState, useEffect } from 'react';
import SearchForm from './Components/SearchForm'
import RepoList from './Components/RepoList'
import './App.css';

const sampleRepos = [
  {
    id: 1,
    name: "react",
    description: "A JavaScript library for building user interfaces",
    stars: 210000,
    url: "https://github.com/facebook/react",
  },
  {
    id: 2,
    name: "vue",
    description: "The Progressive JavaScript Framework",
    stars: 210000,
    url: "https://github.com/vuejs/vue",
  },
  {
    id: 3,
    name: "angular",
    description: "One framework. Mobile & desktop.",
    stars: 88000,
    url: "https://github.com/angular/angular",
  },
];

function App() {
  const [searchText, setSearchText] = useState("");
  const [query, setQuery] = useState("");
  const [repos, setRepos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

    useEffect(() => {
  if (!query) {
    // If no submitted query yet, don’t fetch
    return;
  }

  async function fetchRepos() {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `https://api.github.com/search/repositories?q=${encodeURIComponent(query)}`
      );

      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      const data = await response.json();

      // GitHub returns items in data.items
      const mappedRepos = data.items.map((repo) => ({
        id: repo.id,
        name: repo.name,
        description: repo.description,
        stars: repo.stargazers_count,
        url: repo.html_url,
      }));

      setRepos(mappedRepos);
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong");
      setRepos([]);
    } finally {
      setLoading(false);
    }
  }

  fetchRepos();
}, [query]); // runs whenever the submitted query changes  

    function handleSearchChange(event) {
        setSearchText(event.target.value);
    }

    function handleSearchSubmit(event) {
        event.preventDefault();
        console.log("Searching for:", searchText);
        setQuery(searchText);
    }

  rreturn (
  <div className="app">
      <h1 className="app-title">GitHub Repo Search</h1>
      <SearchForm
        searchText={searchText}
        onSearchChange={handleSearchChange}
        onSearchSubmit={handleSearchSubmit}
      />
      <p>Current search text: {searchText}</p>
      <p>Submitted query: {query}</p>

      {loading && <p className="status status-loading">Loading...</p>}
      {error && <p className="status status-error">Error: {error}</p>}
      {!loading && !error && query && repos.length === 0 && (
        <p className="status status-empty">No results found for "{query}".</p>
      )}
      {!loading && !error && repos.length > 0 && (
        <RepoList repos={repos} />
      )}
  </div>
);
}

export default App;