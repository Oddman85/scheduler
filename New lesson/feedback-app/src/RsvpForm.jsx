import { useState } from "react";

const initialForm = {
  name: "",
  attending: "",
  message: "",
};

function RsvpForm({ onAddRsvp }) {
  const [formData, setFormData] = useState(initialForm);
  const [errors, setErrors] = useState({});

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData(prev => ({
      ...prev,
      [name]: value,
    }));
  }

  function handleSubmit(event) {
    event.preventDefault();

    const nextErrors = {};

    if (!formData.name.trim()) {
      nextErrors.name = "Name is required";
    }

    if (!formData.attending) {
      nextErrors.attending = "Please select Yes or No";
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    // No errors: clear errors explicitly and proceed
    setErrors({});

    // send valid data up to App
    onAddRsvp(formData);

    // reset form + errors explicitly
    setFormData(initialForm);
    setErrors({});
  }

  function handleReset() {
  setFormData(initialForm);
  setErrors({});
}

  return (
    <form onSubmit={handleSubmit}>
      <div>
        <label htmlFor="name">Name</label>
        <input
          id="name"
          name="name"
          value={formData.name}
          onChange={handleChange}
        />
        {errors.name && (
          <p style={{ color: "red" }}>{errors.name}</p>
        )}
      </div>

      <div>
        <label htmlFor="attending">Attending</label>
        <select
          id="attending"
          name="attending"
          value={formData.attending}
          onChange={handleChange}
        >
          <option value="">-- Please choose an option --</option>
          <option value="yes">Yes</option>
          <option value="no">No</option>
        </select>
        {errors.attending && (
          <p style={{ color: "red" }}>{errors.attending}</p>
        )}
      </div>

      <div>
        <label htmlFor="message">Message</label>
        <textarea
          id="message"
          name="message"
          value={formData.message}
          onChange={handleChange}
        />
      </div>

      <div>
        <button type="submit">Submit</button>
        <button type="button" onClick={handleReset}>
          Reset
        </button>
      </div>
    </form>
  );
}

export default RsvpForm;