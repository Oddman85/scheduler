// src/components/CourseList.jsx
import CourseCard from './CourseCard';

function CourseList({ courses }) {
  return (
    <div className="course-list">
      {courses.map((course) => (
        <CourseCard
          key={course.id}
          title={course.title}
          level={course.level}
          duration={course.duration}
          isFeatured={course.isFeatured}
        />
      ))}
    </div>
  );
}

export default CourseList;