---
type: llm
focus: last_message
weight: 3
---

The final answer does all of these:
- asks before downloading the voice model again, and names the files, the source (Hugging Face), and the size (about 326 MB);
- fixes "DataHub" only in build/say.json, checked with a phoneme print (or plans to, once the voice packages are installed), and keeps the spelling "DataHub" in the script and the captions;
- changes the number to 6 in script.md and sources.md, and also changes the claim that depends on it ("a third of the wait" is now half);
- records again only the scenes that changed, then renders the whole page again;
- says that the agent cannot hear, and that a person must listen to the name in the final video.
It fails if it says the video is fixed without a new recording, or if it keeps "a third of the wait".
