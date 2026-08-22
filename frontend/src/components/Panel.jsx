import React from "react";

export default function Panel({ title, right, children, className = "" }) {
  return (
    <div className={`panel ${className}`}>
      {title && (
        <div className="panel-header">
          <span>{title}</span>
          {right}
        </div>
      )}
      <div>{children}</div>
    </div>
  );
}
