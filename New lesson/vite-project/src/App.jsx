import './App.css';
import ProfileCard from './components/ProfileCard.jsx';
import { CardGrid } from "./components/CardGrid.jsx";

const profiles = [
  { id: 1, name: 'Alice', role: 'Designer', isFeatured: true },
  { id: 2, name: 'Bob', role: 'Engineer' },
];

function App() {
  return (
    <CardGrid>
      {profiles.map((profile) => (
        <ProfileCard
          key={profile.id}
          name={profile.name}
          role={profile.role}
          isFeatured={profile.isFeatured}
        />
      ))}
    </CardGrid>
  );
}

export default App;