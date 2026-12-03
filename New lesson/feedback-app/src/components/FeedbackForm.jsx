import { useState } from 'react';

function FeedbackForm() {
  const [form, setForm] = useState({
    name: '',
    rating: '',
  });

  const [errors, setErrors] = useState({});
  const [submissions, setSubmissions] = useState([]); // <- new

  function handleChange(event) {
    const { name, value } = event.target;
    setForm(prevForm => ({
      ...prevForm,
      [name]: value,
    }));
  }

  function handleSubmit(event) {
    event.preventDefault();

    const newErrors = {};

    if (!form.name.trim()) {
      newErrors.name = 'Name is required';
    }

    const ratingNumber = Number(form.rating);
    if (!ratingNumber || ratingNumber < 1 || ratingNumber > 5) {
      newErrors.rating = 'Rating must be a number from 1 to 5';
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    // no errors → accept the form
    setSubmissions(prev => [...prev, form]); // append current form

    // clear form and errors
    setForm({ name: '', rating: '' });
    setErrors({});
  }

  return (
    <>
      <form onSubmit={handleSubmit}>
        <div>
          <label>
            Name:
            <input
              name="name"
              value={form.name}
              onChange={handleChange}
            />
          </label>
          {errors.name && (
            <p className="error">{errors.name}</p>
          )}
        </div>

        <div>
          <label>
            Rating (1–5):
            <input
              name="rating"
              value={form.rating}
              onChange={handleChange}
            />
          </label>
          {errors.rating && (
            <p className="error">{errors.rating}</p>
          )}
        </div>

        <button type="submit">Send</button>
      </form>

      <ul>
        {submissions.map((item, index) => (
          <li key={index}>
            {item.name} — rating: {item.rating}
          </li>
        ))}
      </ul>
    </>
  );
}

export default FeedbackForm;