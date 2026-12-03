// src/components/ProfileCard.jsx
import './ProfileCard.css';

function ProfileCard({ name, role, isFeatured }) {
  const cardClassName = isFeatured
    ? 'profile-card profile-card--featured'
    : 'profile-card';

  return (
    <div className={cardClassName}>
      <h2 className="profile-name">{name}</h2>
      <p className="profile-title">{role}</p>
    </div>
  );
}

export default ProfileCard;