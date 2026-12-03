function CourseCard({ title, level, duration, isFeatured }) {
  return (
    <article className="course-card">
      <header className="course-card__header">
        <h2 className="course-card__title">{title}</h2>

        {isFeatured && (
          <span className="course-card__badge">Featured</span>
        )}
      </header>

      <p className="course-card__level">{level}</p>
      <p className="course-card__duration">{duration}</p>
    </article>
  );
}

export default CourseCard;