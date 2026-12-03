function RepoList({ repos }) {
  return (
    <ul className="repo-list">
      {repos.map((repo) => (
        <RepoListItem key={repo.id} repo={repo} />
      ))}
    </ul>
  );
}