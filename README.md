# Proposal

### What are you going to build? What are the features you intend to show off?

I plan developing a scuba diving simulator/horror game. The idea is to make a third person, likely 2D, scuba diving experience where you must navigate the sea floor and various caves while dealing with extremely limited visibility. Factors like limited oxygen, ascention rates, and nitrogen levels will all be factors working against the player, and will influence how the scuba diver moves and makes decisions. There will also be various deep sea creatures, both good and bad, that the user will have to navigate around or through. A harpoon gun with limited ammunition will play a part in this as well. The goal of the game will be to collect as much info on creatures as possible, while also discovering treasure and conserving resources. Additionally, I want environments to be randomly generated as the user progresses, that way each game is different for the player. I think this will prove to be a good challenge for the agent to work out. 

I intend to show off features like smooth movement, camera angle switches, adaptive enemies/gameplay, and lots of background processes that have plagued my previous projects. I plan on granting the agent some game development tools, likely from python, to simplify the project's code, and maintain a modular structure.

### What kind of agentic loop are you going to use to make this happen? What will be the feedback mechanisms that you will tell the agent to use, to ensure a quality product?

I will be using codex for this project, as the AMP CLI has not been working well with my device lately. I will be implementing the prompt.md loop strategies used on our physics simulator project, and will only be telling the agent when to run, and when to read the updated prompt.md file. I will instruct the agent to read the prompt.md file each time before it begins to generate anything, and I will make various sections in the file to emphasize different aspects of the game. This worked well for the physics simulator and should help me to understand what the agent is actually doing as the project develops. I will also provide a set of tools for the agent to use, this way it doesn't use any libraries or packages that I am completely unfamiliar with. 

# Week 13

### What's working so far on your project? What are your concrete plans for the next week?

My original plans to code this project using c++ and SDL3 have not gone as planned. The scuba diver sprite and the overall art style are not what I envisioned. I plan on switching the tools and languages that the agent has access to in order to improve the game. C# and the Godok package should provide Codex with a much larger array of tools. My goal is to get a clean 32 or 64 bit game running by Monday April 13th. No promises on the overall depth or amount of levels that will be created though.

The movement and description of the game itself seem to have been understood by the prompt very well. It is constantly reenforcing the fact that this is a scuba horror game, and has modeled code to best support that. I hope this holds up in the future after I switch to a different language and tool set. Additionally, the files have been separated out well and are very easy to navigate. Things are looking optimistic.

### What are the smartest and dumbest thing your agent loop did this week? If you're using Amp, link to the relevant threads. What did you change to stop the agent from doing that dumb thing again?

My prompt file loop did some very good and very bad things this week. The good is that the agent created a very modular file structure whcih has made it easy to navigate and understand what different parts of the program do. The movement and game environment have been put together smoothly and the agent has provided a useful .md file to run the game. On the other hand, the prompt file loop has also resulted in an art style that makes the scuba diver look like a bunch of lego pieces, and it is not adhering to my specified 32 bit art style. It became stuck on this weird art style and I have not been able to change it without severely reducing the content in my prompt.md file. This is another reason I am changing the languages and tools.

# Week 14

### Describe how your final product meets or deviates from your proposal from a couple of weeks earlier.

The final version of this game is so much different from what I had initially planed. The original implrmentation of this game was supposed to have a 32-bit art style, where the goal was to explore caves while collecting data on sea animals and finding treasure. I had planned on using C# and the Godot gaming engine. However, this did not work out. As I have mentioned in previous releases and in my video, coding agents are not particularly great as designing high quality art, especially when the only references they have are text descriptions and a couple pictures. I could barely get user's character to even resemble a human scuba diver. Even after researching methods to facilitate communication between Codex and a gaming engine, the art style and gameplay were abysmal.

This prompted me to change to a simple python implementation of the game, where optimization and visibility were the priority, and the quality of art was not as emphasized. I decided to implement a grid map that would contain other simple shaped objects that the agent could easily render. From there I had to develop a view for the user that would simulate limited underwater visibility, without trying to go into a full blown first person experience. I settled on a pixelated cone design that would follow the user's mouse. This took lots of prompting because understanding shapes and screen locations is not one of Codex's strengths. Eventually I ended up with the fog mask and the user's view which would cut through it, and deliver a smooth gradient of visibility to simulate things fading away in the distance. 

To implement the text based elements, I had to prompt the agent to track stats and offer different action options based on the kind of tile the diver was hovering over. I also had to design systems to create probabilities of survival for interactions with sharks and Barracudas. 

Overall, this final project does meet my initial goals of simulating scuba diving and having a little horror element, but the implementation of it did not go to plan at all. It is not as visually impressve as I had once hoped, but the gameplay is smooth and there is a clear goal and style that the game has because of those mishaps early on. 

### Project Demo Link

[![Click here to watch!](https://img.youtube.com/vi/yVs2uBfUYQE/maxresdefault.jpg)](https://www.youtube.com/watch?v=yVs2uBfUYQE)

