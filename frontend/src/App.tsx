import { useEffect, useState } from "react";
import { Header, Disclaimer } from "./components/UI";
import { Hero } from "./features/landing/Hero";
import { Forecast } from "./features/forecast/Forecast";

export default function App() {
  const [dark, setDark] = useState(
    () => localStorage.getItem("cc.theme") === "dark",
  );
  const [workspace, setWorkspace] = useState(location.hash === "#/forecast");
  useEffect(() => {
    const route = () => {
      setWorkspace(location.hash === "#/forecast");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);
  useEffect(() => {
    const mode = dark ? "dark" : "light";
    document.documentElement.dataset.theme = mode;
    localStorage.setItem("cc.theme", mode);
  }, [dark]);
  return (
    <>
      <Header workspace={workspace} dark={dark} toggle={() => setDark(!dark)} />
      {workspace ? <Forecast /> : <Hero />}
      <Disclaimer />
    </>
  );
}
