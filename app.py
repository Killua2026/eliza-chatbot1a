import re
import random
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# ---------- ELIZA ENGINE ----------
# Contraction expansion
CONTRACTIONS = {
    "i'm": "i am", "you're": "you are", "he's": "he is", "she's": "she is",
    "it's": "it is", "we're": "we are", "they're": "they are",
    "i've": "i have", "you've": "you have", "we've": "we have",
    "they've": "they have", "i'd": "i would", "you'd": "you would",
    "he'd": "he would", "she'd": "she would", "we'd": "we would",
    "they'd": "they would", "i'll": "i will", "you'll": "you will",
    "he'll": "he will", "she'll": "she will", "we'll": "we will",
    "they'll": "they will", "can't": "can not", "won't": "will not",
    "don't": "do not", "doesn't": "does not", "didn't": "did not",
    "isn't": "is not", "aren't": "are not", "wasn't": "was not",
    "weren't": "were not", "shouldn't": "should not", "wouldn't": "would not",
    "couldn't": "could not", "mustn't": "must not"
}

# Reflection map (pronoun/verb swap)
REFLECTIONS = {
    "am": "are", "was": "were", "i": "you", "i'd": "you would",
    "i'll": "you will", "i'm": "you're", "i've": "you have",
    "me": "you", "my": "your", "mine": "yours", "you": "me",
    "your": "my", "yours": "mine", "you're": "i'm", "you'll": "i'll",
    "you've": "i've", "are": "am", "yourself": "myself",
    "myself": "yourself", "we": "you", "us": "you", "our": "your"
}

# Fallback responses when no pattern matches
FALLBACKS = [
    "I see.",
    "Please go on.",
    "Tell me more about that.",
    "Can you elaborate?",
    "What does that suggest to you?",
    "How does that make you feel?",
    "Why do you say that?",
    "I'm not sure I understand. Can you rephrase?"
]

# ELIZA rules: each rule has patterns (regex) and a list of responses.
# If 'memory' is True, the matched topic is saved for later recall.
RULES = [
    {
        "patterns": [r"quit|exit|bye|goodbye"],
        "responses": ["Goodbye. It was nice talking to you.", "Take care. Goodbye."],
        "memory": False
    },
    {
        "patterns": [r"hello|hi|hey|good morning|good afternoon|good evening"],
        "responses": [
            "Hello. How are you feeling today?",
            "Hi there. What brings you here?",
            "Good day. How can I help you?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i need (.*)"],
        "responses": [
            "What would it mean to you if you got {0}?",
            "Why do you need {0}?",
            "Suppose you got {0} – what would that be like?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i want (.*)"],
        "responses": [
            "What would happen if you got {0}?",
            "Why do you want {0}?",
            "How would getting {0} change things for you?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i am (.*)"],
        "responses": [
            "Why are you {0}?",
            "How long have you been {0}?",
            "Do you believe it is normal to be {0}?",
            "What does it feel like to be {0}?"
        ],
        "memory": True
    },
    {
        "patterns": [r"i feel (.*)"],
        "responses": [
            "Tell me more about these feelings.",
            "Do you often feel {0}?",
            "When do you usually feel {0}?"
        ],
        "memory": True
    },
    {
        "patterns": [r"i think (.*)"],
        "responses": [
            "Do you really think {0}?",
            "What makes you think {0}?",
            "Are you certain that {0}?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i remember (.*)"],
        "responses": [
            "Do you often think about {0}?",
            "What else do you recall about {0}?",
            "Why do you remember {0} just now?"
        ],
        "memory": True
    },
    {
        "patterns": [r"my (.*)"],
        "responses": [
            "Your {0}? Tell me more.",
            "Why do you mention your {0}?",
            "What about your {0} concerns you?"
        ],
        "memory": True
    },
    {
        "patterns": [r"you are (.*)"],
        "responses": [
            "What makes you think I am {0}?",
            "Why do you say I am {0}?",
            "Perhaps you are really talking about yourself."
        ],
        "memory": False
    },
    {
        "patterns": [r"you (.*) me"],
        "responses": [
            "Why do you think I {0} you?",
            "What makes you say I {0} you?",
            "How do you feel when I seem to {0} you?"
        ],
        "memory": False
    },
    {
        "patterns": [r"you (.*)"],
        "responses": [
            "We were discussing you, not me.",
            "Please don't make this about me.",
            "Let's focus on you.",
            "Why do you bring me up?"
        ],
        "memory": False
    },
    {
        "patterns": [r"what (.*)"],
        "responses": [
            "Why do you ask?",
            "What do you think?",
            "I'm not sure. What are your thoughts?"
        ],
        "memory": False
    },
    {
        "patterns": [r"why (.*)"],
        "responses": [
            "Why do you think that is?",
            "What are your reasons?",
            "What other explanations come to mind?"
        ],
        "memory": False
    },
    {
        "patterns": [r"how (.*)"],
        "responses": [
            "How do you suppose?",
            "Perhaps you can answer that yourself.",
            "What do you imagine the answer might be?"
        ],
        "memory": False
    },
    {
        "patterns": [r"because (.*)"],
        "responses": [
            "Is that the real reason?",
            "What other reasons come to mind?",
            "Does that excuse you?"
        ],
        "memory": False
    },
    {
        "patterns": [r"yes|yeah|yep"],
        "responses": [
            "You seem quite positive.",
            "I understand.",
            "Are you sure?",
            "Alright, go on."
        ],
        "memory": False
    },
    {
        "patterns": [r"no|nope"],
        "responses": [
            "Why not?",
            "Are you always so negative?",
            "Tell me more about that."
        ],
        "memory": False
    },
    {
        "patterns": [r"maybe|perhaps"],
        "responses": [
            "You don't seem certain.",
            "Why the uncertainty?",
            "What would help you decide?"
        ],
        "memory": False
    },
    {
        "patterns": [r"always|i always (.*)"],
        "responses": [
            "Can you think of a specific example?",
            "Really, always?",
            "What would happen if it were not always the case?"
        ],
        "memory": False
    },
    {
        "patterns": [r"never|i never (.*)"],
        "responses": [
            "Can you think of a specific example?",
            "Really, never?",
            "What would it be like if you did?"
        ],
        "memory": False
    },
    {
        "patterns": [r"sorry|apologize"],
        "responses": [
            "Please don't apologize.",
            "Apologies are not necessary.",
            "What feelings do you have when you apologize?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i love (.*)"],
        "responses": [
            "Tell me more about your love for {0}.",
            "What does loving {0} mean to you?",
            "How does loving {0} make you feel?"
        ],
        "memory": False
    },
    {
        "patterns": [r"i hate (.*)"],
        "responses": [
            "Why do you hate {0}?",
            "What about {0} bothers you?",
            "How long have you felt this way?"
        ],
        "memory": False
    },
    {
        "patterns": [r"nobody (.*)"],
        "responses": [
            "Who exactly are you thinking of?",
            "Why do you say nobody?",
            "Perhaps you feel isolated."
        ],
        "memory": False
    },
    {
        "patterns": [r"everyone (.*)"],
        "responses": [
            "Can you be more specific?",
            "Really, everyone?",
            "What makes you think that?"
        ],
        "memory": False
    },
    {
        "patterns": [r"dream(.*)"],
        "responses": [
            "What does that dream suggest to you?",
            "Do you dream often?",
            "What persons appear in your dreams?",
            "Are you disturbed by your dreams?"
        ],
        "memory": False
    }
]


class Eliza:
    def __init__(self):
        self.memory = []   # topic memory stack
        self.last_input = ""

    def reflect(self, phrase):
        """Swap pronouns/verbs in a phrase."""
        words = phrase.split()
        reflected_words = []
        for w in words:
            # Remove trailing punctuation for lookup, then put it back
            base = w.rstrip(".,!?;:")
            punct = w[len(base):]
            reflected_base = REFLECTIONS.get(base.lower(), base)
            reflected_words.append(reflected_base + punct)
        return " ".join(reflected_words)

    def preprocess(self, text):
        """Expand contractions, lowercase, remove punctuation."""
        text = text.lower()
        for contraction, expansion in CONTRACTIONS.items():
            text = text.replace(contraction, expansion)
        # Remove all non-word, non-space characters
        text = re.sub(r'[^\w\s]', '', text)
        # Collapse multiple spaces
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def respond(self, user_input):
        if not user_input.strip():
            return "Please say something."

        original = user_input
        clean = self.preprocess(user_input)
        self.last_input = clean

        # Try each rule in order
        for rule in RULES:
            for pattern in rule["patterns"]:
                match = re.match(pattern, clean, re.IGNORECASE)
                if match:
                    # Pick a random response
                    response_template = random.choice(rule["responses"])
                    # Build reflected groups (skip group 0, the full match)
                    groups = match.groups()
                    reflected_groups = [self.reflect(g) for g in groups]
                    response = response_template.format(*reflected_groups)

                    # Save to memory if the rule asks for it
                    if rule.get("memory") and groups:
                        # Store the first captured topic as "your <topic>"
                        topic = reflected_groups[0] if reflected_groups else groups[0]
                        mem_item = f"your {topic}"
                        self.memory.append(mem_item)

                    return response

        # No pattern matched – try memory recall
        if self.memory:
            topic = self.memory.pop(0)  # FIFO recall
            return f"Earlier you mentioned {topic}. Tell me more about that."

        # Ultimate fallback
        return random.choice(FALLBACKS)


# ---------- FLASK ROUTES ----------
# Single global ELIZA instance (for demo, one conversation)
eliza = Eliza()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get('message', '')
    response = eliza.respond(user_message)
    return jsonify({'response': response})

if __name__ == '__main__':
    app.run(debug=True)