import { createContext, useContext } from "react";
export const Workspace = createContext<any>(null);
export const useSpace = () => useContext(Workspace);
