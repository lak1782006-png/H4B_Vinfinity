import { createContext, useContext } from "react";
export const Language = createContext(false);
export function useCopy() {
  const en = useContext(Language);
  return (vi: string, english: string) => (en ? english : vi);
}
