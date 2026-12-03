// src/BookList.jsx
import { useState, useEffect } from "react";

function BookList({ query }) {
  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchBooks() {
      try {
        setLoading(true);
        setError(null);

        const response = await fetch(
          `https://openlibrary.org/search.json?q=${query}`
        );

        if (!response.ok) {
          throw new Error("Failed to fetch books");
        }

        const data = await response.json();
        setBooks(data.docs);
      } catch (err) {
        setError(err.message || "Something went wrong");
        setBooks(null);
      } finally {
        setLoading(false);
      }
    }

    fetchBooks();
  }, [query]); // 👈 runs on mount and whenever `query` changes

  // four UI states:
  if (loading) {
    return <p>Loading books...</p>;
  }

  if (error) {
    return <p style={{ color: "red" }}>{error}</p>;
  }

  if (books && books.length === 0) {
    return <p>No books found.</p>;
  }

  return (
    <ul>
      {books && books.map((book) => (
        <li key={book.key}>{book.title}</li>
      ))}
    </ul>
  );
}

export default BookList;