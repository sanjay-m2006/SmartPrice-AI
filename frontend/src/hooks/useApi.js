import { useEffect, useState } from "react";

/** Tiny data-fetching hook with loading / error state. */
export default function useApi(fetcher, deps = [], map = (d) => d) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    fetcher()
      .then((res) => alive && setData(map(res.data)))
      .catch((err) => alive && setError(err))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, loading, error };
}
