function RepoListItem({ repo }) {
  return (
    <li className="repo-card">
      <h2 className="repo-name">
        <a href={repo.url} target="_blank" rel="noreferrer">
          {repo.name}
        </a>
      </h2>
      <p className="repo-description">
        {repo.description || "No description provided."}
      </p>
      <p className="repo-stars">
        ⭐ {repo.stars.toLocaleString()} stars
      </p>
    </li>
  );
}

export default RepoListItem;