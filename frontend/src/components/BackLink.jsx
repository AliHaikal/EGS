import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

export default function BackLink({ to, children }) {
  return <Link to={to} className="back-btn"><ArrowLeft size={16} aria-hidden="true" /> {children}</Link>;
}
