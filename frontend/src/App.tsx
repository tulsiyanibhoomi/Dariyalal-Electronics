export function App() {
  const appName =
    import.meta.env.VITE_APP_NAME || "Dariyalal Electronics";

  return (
    <main>
      <h1>{appName}</h1>
      <p>Initial frontend setup verified.</p>
    </main>
  );
}

export default App;
