function SearchForm({ searchText, onSearchChange, onSearchSubmit }) {
  return (
    <form className="search-form" onSubmit={onSearchSubmit}>
      <label className="search-label">
        Search repos:
        <input
          className="search-input"
          type="text"
          value={searchText}
          onChange={onSearchChange}
        />
      </label>
      <button className="search-button" type="submit">
        Search
      </button>
    </form>
  );
}