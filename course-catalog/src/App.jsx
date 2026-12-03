import CourseList from './components/CourseList';
import './App.css'
import React, { useState } from 'react';

const courses = [
  {
    id: 1,
    title: 'Intro to JavaScript',
    level: 'Beginner',
    duration: '4 weeks',
    isFeatured: true,
  },
  {
    id: 2,
    title: 'React for Frontend Devs',
    level: 'Intermediate',
    duration: '6 weeks',
    isFeatured: false,
  },
  {
    id: 3,
    title: 'CSS Layouts Deep Dive',
    level: 'Beginner',
    duration: '3 weeks',
    isFeatured: false,
  },
  {
    id: 4,
    title: 'Fullstack Architecture Basics',
    level: 'Advanced',
    duration: '8 weeks',
    isFeatured: true,
  },
];

function App() {
  const [count, setCount] = useState(10);

  return (
    <div>
      <p>Sheep: {count}</p>
      <button onClick={() => setCount(count + 1)}>+1 Sheep</button>
    </div>
  );
}

export default App;