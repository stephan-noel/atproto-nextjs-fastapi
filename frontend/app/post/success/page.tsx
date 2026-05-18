import { link } from "@/lib/styles";

export default async function PostSuccess({
  searchParams,
}: {
  searchParams: Promise<{
    pds_url: string;
    repo: string;
    rkey: string;
    at_uri: string;
  }>;
}) {
  const { pds_url, repo, rkey, at_uri } = await searchParams;
  return (
    <article className="P-2">
      <h2>Success!</h2>
      <p>
        The post record has been created on your PDS. It should be visible at:
      </p>
      <ul>
        <li>
          Your PDS's{" "}
          <a
            href={`${pds_url}/xrpc/com.atproto.repo.getRecord?repo=${repo}&amp;collection=app.bsky.feed.post&amp;rkey=${rkey}`}
            className={link}
          >
            <code>com.atproto.repo.getRecord</code> API
          </a>
        </li>
        <li>
          <a
            href={`https://bsky.app/profile/${repo}/post/${rkey}`}
            className={link}
          >
            The Bluesky web app
          </a>
        </li>
        <li>
          Independent Bluesky apps like{" "}
          <a
            href={`https://blacksky.community/profile/${repo}/post/${rkey}`}
            className={link}
          >
            Blacksky
          </a>
        </li>
        <li>
          The{" "}
          <a href={`https://pdsls.dev/${at_uri}`} className={link}>
            PDSls
          </a>{" "}
          AT Protocol Explorer tool
        </li>
        <li>...and many other places that speak AT Protocol!</li>
      </ul>
    </article>
  );
}
