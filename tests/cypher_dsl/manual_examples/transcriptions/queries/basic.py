"""Public-DSL transcriptions for the basic query page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/queries/basic.json``; these transcriptions do not restate it. The page's graph
set-up gets a transcription too, because it is an ordinary CREATE query the library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    all_shortest,
    count,
    create,
    desc,
    fn,
    label,
    match,
    name,
    node,
    path_pattern,
    path_phrase,
    type_,
)


def setup_movie_graph() -> Statement:
    """Create the films, people and credits the examples on this page query."""
    TheMatrix = node(
        "Movie",
        name="TheMatrix",
        properties={"title": "The Matrix", "released": 1999, "tagline": "Welcome to the Real World"},
    )
    Keanu = node("Person", name="Keanu", properties={"name": "Keanu Reeves", "born": 1964})
    Carrie = node("Person", name="Carrie", properties={"name": "Carrie-Anne Moss", "born": 1967})
    Laurence = node("Person", name="Laurence", properties={"name": "Laurence Fishburne", "born": 1961})
    Hugo = node("Person", name="Hugo", properties={"name": "Hugo Weaving", "born": 1960})
    LillyW = node("Person", name="LillyW", properties={"name": "Lilly Wachowski", "born": 1967})
    LanaW = node("Person", name="LanaW", properties={"name": "Lana Wachowski", "born": 1965})
    JoelS = node("Person", name="JoelS", properties={"name": "Joel Silver", "born": 1952})
    Emil = node("Person", name="Emil", properties={"name": "Emil Eifrem", "born": 1978})
    TheMatrixReloaded = node(
        "Movie",
        name="TheMatrixReloaded",
        properties={"title": "The Matrix Reloaded", "released": 2003, "tagline": "Free your mind"},
    )
    TheMatrixRevolutions = node(
        "Movie",
        name="TheMatrixRevolutions",
        properties={
            "title": "The Matrix Revolutions",
            "released": 2003,
            "tagline": "Everything that has a beginning has an end",
        },
    )
    TheDevilsAdvocate = node(
        "Movie",
        name="TheDevilsAdvocate",
        properties={"title": "The Devil's Advocate", "released": 1997, "tagline": "Evil has its winning ways"},
    )
    Charlize = node("Person", name="Charlize", properties={"name": "Charlize Theron", "born": 1975})
    Al = node("Person", name="Al", properties={"name": "Al Pacino", "born": 1940})
    Taylor = node("Person", name="Taylor", properties={"name": "Taylor Hackford", "born": 1944})
    AFewGoodMen = node(
        "Movie",
        name="AFewGoodMen",
        properties={
            "title": "A Few Good Men",
            "released": 1992,
            "tagline": (
                "In the heart of the nation's capital, in a courthouse of the U.S. government, "
                "one man will stop at nothing to keep his honor, and one will stop at nothing "
                "to find the truth."
            ),
        },
    )
    TomC = node("Person", name="TomC", properties={"name": "Tom Cruise", "born": 1962})
    JackN = node("Person", name="JackN", properties={"name": "Jack Nicholson", "born": 1937})
    DemiM = node("Person", name="DemiM", properties={"name": "Demi Moore", "born": 1962})
    KevinB = node("Person", name="KevinB", properties={"name": "Kevin Bacon", "born": 1958})
    KieferS = node("Person", name="KieferS", properties={"name": "Kiefer Sutherland", "born": 1966})
    NoahW = node("Person", name="NoahW", properties={"name": "Noah Wyle", "born": 1971})
    CubaG = node("Person", name="CubaG", properties={"name": "Cuba Gooding Jr.", "born": 1968})
    KevinP = node("Person", name="KevinP", properties={"name": "Kevin Pollak", "born": 1957})
    JTW = node("Person", name="JTW", properties={"name": "J.T. Walsh", "born": 1943})
    JamesM = node("Person", name="JamesM", properties={"name": "James Marshall", "born": 1967})
    ChristopherG = node("Person", name="ChristopherG", properties={"name": "Christopher Guest", "born": 1948})
    RobR = node("Person", name="RobR", properties={"name": "Rob Reiner", "born": 1947})
    AaronS = node("Person", name="AaronS", properties={"name": "Aaron Sorkin", "born": 1961})
    TopGun = node(
        "Movie",
        name="TopGun",
        properties={"title": "Top Gun", "released": 1986, "tagline": "I feel the need, the need for speed."},
    )
    KellyM = node("Person", name="KellyM", properties={"name": "Kelly McGillis", "born": 1957})
    ValK = node("Person", name="ValK", properties={"name": "Val Kilmer", "born": 1959})
    AnthonyE = node("Person", name="AnthonyE", properties={"name": "Anthony Edwards", "born": 1962})
    TomS = node("Person", name="TomS", properties={"name": "Tom Skerritt", "born": 1933})
    MegR = node("Person", name="MegR", properties={"name": "Meg Ryan", "born": 1961})
    TonyS = node("Person", name="TonyS", properties={"name": "Tony Scott", "born": 1944})
    JimC = node("Person", name="JimC", properties={"name": "Jim Cash", "born": 1941})
    JerryMaguire = node(
        "Movie",
        name="JerryMaguire",
        properties={"title": "Jerry Maguire", "released": 2000, "tagline": "The rest of his life begins now."},
    )
    ReneeZ = node("Person", name="ReneeZ", properties={"name": "Renee Zellweger", "born": 1969})
    KellyP = node("Person", name="KellyP", properties={"name": "Kelly Preston", "born": 1962})
    JerryO = node("Person", name="JerryO", properties={"name": "Jerry O'Connell", "born": 1974})
    JayM = node("Person", name="JayM", properties={"name": "Jay Mohr", "born": 1970})
    BonnieH = node("Person", name="BonnieH", properties={"name": "Bonnie Hunt", "born": 1961})
    ReginaK = node("Person", name="ReginaK", properties={"name": "Regina King", "born": 1971})
    JonathanL = node("Person", name="JonathanL", properties={"name": "Jonathan Lipnicki", "born": 1996})
    CameronC = node("Person", name="CameronC", properties={"name": "Cameron Crowe", "born": 1957})
    StandByMe = node(
        "Movie",
        name="StandByMe",
        properties={
            "title": "Stand By Me",
            "released": 1986,
            "tagline": (
                "For some, it's the last real taste of innocence, and the first real taste of "
                "life. But for everyone, it's the time that memories are made of."
            ),
        },
    )
    RiverP = node("Person", name="RiverP", properties={"name": "River Phoenix", "born": 1970})
    CoreyF = node("Person", name="CoreyF", properties={"name": "Corey Feldman", "born": 1971})
    WilW = node("Person", name="WilW", properties={"name": "Wil Wheaton", "born": 1972})
    JohnC = node("Person", name="JohnC", properties={"name": "John Cusack", "born": 1966})
    MarshallB = node("Person", name="MarshallB", properties={"name": "Marshall Bell", "born": 1942})
    AsGoodAsItGets = node(
        "Movie",
        name="AsGoodAsItGets",
        properties={
            "title": "As Good as It Gets",
            "released": 1997,
            "tagline": "A comedy from the heart that goes for the throat.",
        },
    )
    HelenH = node("Person", name="HelenH", properties={"name": "Helen Hunt", "born": 1963})
    GregK = node("Person", name="GregK", properties={"name": "Greg Kinnear", "born": 1963})
    JamesB = node("Person", name="JamesB", properties={"name": "James L. Brooks", "born": 1940})
    WhatDreamsMayCome = node(
        "Movie",
        name="WhatDreamsMayCome",
        properties={
            "title": "What Dreams May Come",
            "released": 1998,
            "tagline": "After life there is more. The end is just the beginning.",
        },
    )
    AnnabellaS = node("Person", name="AnnabellaS", properties={"name": "Annabella Sciorra", "born": 1960})
    MaxS = node("Person", name="MaxS", properties={"name": "Max von Sydow", "born": 1929})
    WernerH = node("Person", name="WernerH", properties={"name": "Werner Herzog", "born": 1942})
    Robin = node("Person", name="Robin", properties={"name": "Robin Williams", "born": 1951})
    VincentW = node("Person", name="VincentW", properties={"name": "Vincent Ward", "born": 1956})
    SnowFallingonCedars = node(
        "Movie",
        name="SnowFallingonCedars",
        properties={"title": "Snow Falling on Cedars", "released": 1999, "tagline": "First loves last. Forever."},
    )
    EthanH = node("Person", name="EthanH", properties={"name": "Ethan Hawke", "born": 1970})
    RickY = node("Person", name="RickY", properties={"name": "Rick Yune", "born": 1971})
    JamesC = node("Person", name="JamesC", properties={"name": "James Cromwell", "born": 1940})
    ScottH = node("Person", name="ScottH", properties={"name": "Scott Hicks", "born": 1953})
    YouveGotMail = node(
        "Movie",
        name="YouveGotMail",
        properties={"title": "You've Got Mail", "released": 1998, "tagline": "At odds in life... in love on-line."},
    )
    ParkerP = node("Person", name="ParkerP", properties={"name": "Parker Posey", "born": 1968})
    DaveC = node("Person", name="DaveC", properties={"name": "Dave Chappelle", "born": 1973})
    SteveZ = node("Person", name="SteveZ", properties={"name": "Steve Zahn", "born": 1967})
    TomH = node("Person", name="TomH", properties={"name": "Tom Hanks", "born": 1956})
    NoraE = node("Person", name="NoraE", properties={"name": "Nora Ephron", "born": 1941})
    SleeplessInSeattle = node(
        "Movie",
        name="SleeplessInSeattle",
        properties={
            "title": "Sleepless in Seattle",
            "released": 1993,
            "tagline": (
                "What if someone you never met, someone you never saw, someone you never knew "
                "was the only someone for you?"
            ),
        },
    )
    RitaW = node("Person", name="RitaW", properties={"name": "Rita Wilson", "born": 1956})
    BillPull = node("Person", name="BillPull", properties={"name": "Bill Pullman", "born": 1953})
    VictorG = node("Person", name="VictorG", properties={"name": "Victor Garber", "born": 1949})
    RosieO = node("Person", name="RosieO", properties={"name": "Rosie O'Donnell", "born": 1962})
    JoeVersustheVolcano = node(
        "Movie",
        name="JoeVersustheVolcano",
        properties={
            "title": "Joe Versus the Volcano",
            "released": 1990,
            "tagline": "A story of love, lava and burning desire.",
        },
    )
    JohnS = node("Person", name="JohnS", properties={"name": "John Patrick Stanley", "born": 1950})
    Nathan = node("Person", name="Nathan", properties={"name": "Nathan Lane", "born": 1956})
    WhenHarryMetSally = node(
        "Movie",
        name="WhenHarryMetSally",
        properties={
            "title": "When Harry Met Sally",
            "released": 1998,
            "tagline": "Can two friends sleep together and still love each other in the morning?",
        },
    )
    BillyC = node("Person", name="BillyC", properties={"name": "Billy Crystal", "born": 1948})
    CarrieF = node("Person", name="CarrieF", properties={"name": "Carrie Fisher", "born": 1956})
    BrunoK = node("Person", name="BrunoK", properties={"name": "Bruno Kirby", "born": 1949})
    ThatThingYouDo = node(
        "Movie",
        name="ThatThingYouDo",
        properties={
            "title": "That Thing You Do",
            "released": 1996,
            "tagline": "In every life there comes a time when that thing you dream becomes that thing you do",
        },
    )
    LivT = node("Person", name="LivT", properties={"name": "Liv Tyler", "born": 1977})
    TheReplacements = node(
        "Movie",
        name="TheReplacements",
        properties={
            "title": "The Replacements",
            "released": 2000,
            "tagline": "Pain heals, Chicks dig scars... Glory lasts forever",
        },
    )
    Brooke = node("Person", name="Brooke", properties={"name": "Brooke Langton", "born": 1970})
    Gene = node("Person", name="Gene", properties={"name": "Gene Hackman", "born": 1930})
    Orlando = node("Person", name="Orlando", properties={"name": "Orlando Jones", "born": 1968})
    Howard = node("Person", name="Howard", properties={"name": "Howard Deutch", "born": 1950})
    RescueDawn = node(
        "Movie",
        name="RescueDawn",
        properties={
            "title": "RescueDawn",
            "released": 2006,
            "tagline": "Based on the extraordinary true story of one man's fight for freedom",
        },
    )
    ChristianB = node("Person", name="ChristianB", properties={"name": "Christian Bale", "born": 1974})
    ZachG = node("Person", name="ZachG", properties={"name": "Zach Grenier", "born": 1954})
    TheBirdcage = node(
        "Movie",
        name="TheBirdcage",
        properties={"title": "The Birdcage", "released": 1996, "tagline": "Come as you are"},
    )
    MikeN = node("Person", name="MikeN", properties={"name": "Mike Nichols", "born": 1931})
    Unforgiven = node(
        "Movie",
        name="Unforgiven",
        properties={"title": "Unforgiven", "released": 1992, "tagline": "It's a hell of a thing, killing a man"},
    )
    RichardH = node("Person", name="RichardH", properties={"name": "Richard Harris", "born": 1930})
    ClintE = node("Person", name="ClintE", properties={"name": "Clint Eastwood", "born": 1930})
    JohnnyMnemonic = node(
        "Movie",
        name="JohnnyMnemonic",
        properties={
            "title": "Johnny Mnemonic",
            "released": 1995,
            "tagline": "The hottest data on earth. In the coolest head in town",
        },
    )
    Takeshi = node("Person", name="Takeshi", properties={"name": "Takeshi Kitano", "born": 1947})
    Dina = node("Person", name="Dina", properties={"name": "Dina Meyer", "born": 1968})
    IceT = node("Person", name="IceT", properties={"name": "Ice-T", "born": 1958})
    RobertL = node("Person", name="RobertL", properties={"name": "Robert Longo", "born": 1953})
    CloudAtlas = node(
        "Movie",
        name="CloudAtlas",
        properties={"title": "Cloud Atlas", "released": 2012, "tagline": "Everything is connected"},
    )
    HalleB = node("Person", name="HalleB", properties={"name": "Halle Berry", "born": 1966})
    JimB = node("Person", name="JimB", properties={"name": "Jim Broadbent", "born": 1949})
    TomT = node("Person", name="TomT", properties={"name": "Tom Tykwer", "born": 1965})
    DavidMitchell = node("Person", name="DavidMitchell", properties={"name": "David Mitchell", "born": 1969})
    StefanArndt = node("Person", name="StefanArndt", properties={"name": "Stefan Arndt", "born": 1961})
    TheDaVinciCode = node(
        "Movie",
        name="TheDaVinciCode",
        properties={"title": "The Da Vinci Code", "released": 2006, "tagline": "Break The Codes"},
    )
    IanM = node("Person", name="IanM", properties={"name": "Ian McKellen", "born": 1939})
    AudreyT = node("Person", name="AudreyT", properties={"name": "Audrey Tautou", "born": 1976})
    PaulB = node("Person", name="PaulB", properties={"name": "Paul Bettany", "born": 1971})
    RonH = node("Person", name="RonH", properties={"name": "Ron Howard", "born": 1954})
    VforVendetta = node(
        "Movie",
        name="VforVendetta",
        properties={"title": "V for Vendetta", "released": 2006, "tagline": "Freedom! Forever!"},
    )
    NatalieP = node("Person", name="NatalieP", properties={"name": "Natalie Portman", "born": 1981})
    StephenR = node("Person", name="StephenR", properties={"name": "Stephen Rea", "born": 1946})
    JohnH = node("Person", name="JohnH", properties={"name": "John Hurt", "born": 1940})
    BenM = node("Person", name="BenM", properties={"name": "Ben Miles", "born": 1967})
    SpeedRacer = node(
        "Movie",
        name="SpeedRacer",
        properties={"title": "Speed Racer", "released": 2008, "tagline": "Speed has no limits"},
    )
    EmileH = node("Person", name="EmileH", properties={"name": "Emile Hirsch", "born": 1985})
    JohnG = node("Person", name="JohnG", properties={"name": "John Goodman", "born": 1960})
    SusanS = node("Person", name="SusanS", properties={"name": "Susan Sarandon", "born": 1946})
    MatthewF = node("Person", name="MatthewF", properties={"name": "Matthew Fox", "born": 1966})
    ChristinaR = node("Person", name="ChristinaR", properties={"name": "Christina Ricci", "born": 1980})
    Rain = node("Person", name="Rain", properties={"name": "Rain", "born": 1982})
    NinjaAssassin = node(
        "Movie",
        name="NinjaAssassin",
        properties={
            "title": "Ninja Assassin",
            "released": 2009,
            "tagline": "Prepare to enter a secret world of assassins",
        },
    )
    NaomieH = node("Person", name="NaomieH", properties={"name": "Naomie Harris"})
    TheGreenMile = node(
        "Movie",
        name="TheGreenMile",
        properties={"title": "The Green Mile", "released": 1999, "tagline": "Walk a mile you'll never forget."},
    )
    MichaelD = node("Person", name="MichaelD", properties={"name": "Michael Clarke Duncan", "born": 1957})
    DavidM = node("Person", name="DavidM", properties={"name": "David Morse", "born": 1953})
    SamR = node("Person", name="SamR", properties={"name": "Sam Rockwell", "born": 1968})
    GaryS = node("Person", name="GaryS", properties={"name": "Gary Sinise", "born": 1955})
    PatriciaC = node("Person", name="PatriciaC", properties={"name": "Patricia Clarkson", "born": 1959})
    FrankD = node("Person", name="FrankD", properties={"name": "Frank Darabont", "born": 1959})
    FrostNixon = node(
        "Movie",
        name="FrostNixon",
        properties={
            "title": "Frost/Nixon",
            "released": 2008,
            "tagline": "400 million people were waiting for the truth.",
        },
    )
    FrankL = node("Person", name="FrankL", properties={"name": "Frank Langella", "born": 1938})
    MichaelS = node("Person", name="MichaelS", properties={"name": "Michael Sheen", "born": 1969})
    OliverP = node("Person", name="OliverP", properties={"name": "Oliver Platt", "born": 1960})
    Hoffa = node(
        "Movie",
        name="Hoffa",
        properties={"title": "Hoffa", "released": 1992, "tagline": "He didn't want law. He wanted justice."},
    )
    DannyD = node("Person", name="DannyD", properties={"name": "Danny DeVito", "born": 1944})
    JohnR = node("Person", name="JohnR", properties={"name": "John C. Reilly", "born": 1965})
    Apollo13 = node(
        "Movie",
        name="Apollo13",
        properties={"title": "Apollo 13", "released": 1995, "tagline": "Houston, we have a problem."},
    )
    EdH = node("Person", name="EdH", properties={"name": "Ed Harris", "born": 1950})
    BillPax = node("Person", name="BillPax", properties={"name": "Bill Paxton", "born": 1955})
    Twister = node(
        "Movie",
        name="Twister",
        properties={"title": "Twister", "released": 1996, "tagline": "Don't Breathe. Don't Look Back."},
    )
    PhilipH = node("Person", name="PhilipH", properties={"name": "Philip Seymour Hoffman", "born": 1967})
    JanB = node("Person", name="JanB", properties={"name": "Jan de Bont", "born": 1943})
    CastAway = node(
        "Movie",
        name="CastAway",
        properties={"title": "Cast Away", "released": 2000, "tagline": "At the edge of the world, his journey begins."},
    )
    RobertZ = node("Person", name="RobertZ", properties={"name": "Robert Zemeckis", "born": 1951})
    OneFlewOvertheCuckoosNest = node(
        "Movie",
        name="OneFlewOvertheCuckoosNest",
        properties={
            "title": "One Flew Over the Cuckoo's Nest",
            "released": 1975,
            "tagline": "If he's crazy, what does that make you?",
        },
    )
    MilosF = node("Person", name="MilosF", properties={"name": "Milos Forman", "born": 1932})
    SomethingsGottaGive = node(
        "Movie", name="SomethingsGottaGive", properties={"title": "Something's Gotta Give", "released": 2003}
    )
    DianeK = node("Person", name="DianeK", properties={"name": "Diane Keaton", "born": 1946})
    NancyM = node("Person", name="NancyM", properties={"name": "Nancy Meyers", "born": 1949})
    BicentennialMan = node(
        "Movie",
        name="BicentennialMan",
        properties={
            "title": "Bicentennial Man",
            "released": 1999,
            "tagline": "One robot's 200 year journey to become an ordinary man.",
        },
    )
    ChrisC = node("Person", name="ChrisC", properties={"name": "Chris Columbus", "born": 1958})
    CharlieWilsonsWar = node(
        "Movie",
        name="CharlieWilsonsWar",
        properties={
            "title": "Charlie Wilson's War",
            "released": 2007,
            "tagline": (
                "A stiff drink. A little mascara. A lot of nerve. Who said they couldn't bring down the Soviet empire."
            ),
        },
    )
    JuliaR = node("Person", name="JuliaR", properties={"name": "Julia Roberts", "born": 1967})
    ThePolarExpress = node(
        "Movie",
        name="ThePolarExpress",
        properties={"title": "The Polar Express", "released": 2004, "tagline": "This Holiday Season... Believe"},
    )
    ALeagueofTheirOwn = node(
        "Movie",
        name="ALeagueofTheirOwn",
        properties={
            "title": "A League of Their Own",
            "released": 1992,
            "tagline": "Once in a lifetime you get a chance to do something different.",
        },
    )
    Madonna = node("Person", name="Madonna", properties={"name": "Madonna", "born": 1954})
    GeenaD = node("Person", name="GeenaD", properties={"name": "Geena Davis", "born": 1956})
    LoriP = node("Person", name="LoriP", properties={"name": "Lori Petty", "born": 1963})
    PennyM = node("Person", name="PennyM", properties={"name": "Penny Marshall", "born": 1943})
    PaulBlythe = node("Person", name="PaulBlythe", properties={"name": "Paul Blythe"})
    AngelaScope = node("Person", name="AngelaScope", properties={"name": "Angela Scope"})
    JessicaThompson = node("Person", name="JessicaThompson", properties={"name": "Jessica Thompson"})
    JamesThompson = node("Person", name="JamesThompson", properties={"name": "James Thompson"})
    return (
        create(TheMatrix)
        .create(Keanu)
        .create(Carrie)
        .create(Laurence)
        .create(Hugo)
        .create(LillyW)
        .create(LanaW)
        .create(JoelS)
        .create(
            Keanu.relationship_to(TheMatrix, "ACTED_IN", properties={"roles": ["Neo"]}),
            Carrie.relationship_to(TheMatrix, "ACTED_IN", properties={"roles": ["Trinity"]}),
            Laurence.relationship_to(TheMatrix, "ACTED_IN", properties={"roles": ["Morpheus"]}),
            Hugo.relationship_to(TheMatrix, "ACTED_IN", properties={"roles": ["Agent Smith"]}),
            LillyW.relationship_to(TheMatrix, "DIRECTED"),
            LanaW.relationship_to(TheMatrix, "DIRECTED"),
            JoelS.relationship_to(TheMatrix, "PRODUCED"),
        )
        .create(Emil)
        .create(Emil.relationship_to(TheMatrix, "ACTED_IN", properties={"roles": ["Emil"]}))
        .create(TheMatrixReloaded)
        .create(
            Keanu.relationship_to(TheMatrixReloaded, "ACTED_IN", properties={"roles": ["Neo"]}),
            Carrie.relationship_to(TheMatrixReloaded, "ACTED_IN", properties={"roles": ["Trinity"]}),
            Laurence.relationship_to(TheMatrixReloaded, "ACTED_IN", properties={"roles": ["Morpheus"]}),
            Hugo.relationship_to(TheMatrixReloaded, "ACTED_IN", properties={"roles": ["Agent Smith"]}),
            LillyW.relationship_to(TheMatrixReloaded, "DIRECTED"),
            LanaW.relationship_to(TheMatrixReloaded, "DIRECTED"),
            JoelS.relationship_to(TheMatrixReloaded, "PRODUCED"),
        )
        .create(TheMatrixRevolutions)
        .create(
            Keanu.relationship_to(TheMatrixRevolutions, "ACTED_IN", properties={"roles": ["Neo"]}),
            Carrie.relationship_to(TheMatrixRevolutions, "ACTED_IN", properties={"roles": ["Trinity"]}),
            Laurence.relationship_to(TheMatrixRevolutions, "ACTED_IN", properties={"roles": ["Morpheus"]}),
            Hugo.relationship_to(TheMatrixRevolutions, "ACTED_IN", properties={"roles": ["Agent Smith"]}),
            LillyW.relationship_to(TheMatrixRevolutions, "DIRECTED"),
            LanaW.relationship_to(TheMatrixRevolutions, "DIRECTED"),
            JoelS.relationship_to(TheMatrixRevolutions, "PRODUCED"),
        )
        .create(TheDevilsAdvocate)
        .create(Charlize)
        .create(Al)
        .create(Taylor)
        .create(
            Keanu.relationship_to(TheDevilsAdvocate, "ACTED_IN", properties={"roles": ["Kevin Lomax"]}),
            Charlize.relationship_to(TheDevilsAdvocate, "ACTED_IN", properties={"roles": ["Mary Ann Lomax"]}),
            Al.relationship_to(TheDevilsAdvocate, "ACTED_IN", properties={"roles": ["John Milton"]}),
            Taylor.relationship_to(TheDevilsAdvocate, "DIRECTED"),
        )
        .create(AFewGoodMen)
        .create(TomC)
        .create(JackN)
        .create(DemiM)
        .create(KevinB)
        .create(KieferS)
        .create(NoahW)
        .create(CubaG)
        .create(KevinP)
        .create(JTW)
        .create(JamesM)
        .create(ChristopherG)
        .create(RobR)
        .create(AaronS)
        .create(
            TomC.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Lt. Daniel Kaffee"]}),
            JackN.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Col. Nathan R. Jessup"]}),
            DemiM.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Lt. Cdr. JoAnne Galloway"]}),
            KevinB.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Capt. Jack Ross"]}),
            KieferS.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Lt. Jonathan Kendrick"]}),
            NoahW.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Cpl. Jeffrey Barnes"]}),
            CubaG.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Cpl. Carl Hammaker"]}),
            KevinP.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Lt. Sam Weinberg"]}),
            JTW.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Lt. Col. Matthew Andrew Markinson"]}),
            JamesM.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Pfc. Louden Downey"]}),
            ChristopherG.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Dr. Stone"]}),
            AaronS.relationship_to(AFewGoodMen, "ACTED_IN", properties={"roles": ["Man in Bar"]}),
            RobR.relationship_to(AFewGoodMen, "DIRECTED"),
            AaronS.relationship_to(AFewGoodMen, "WROTE"),
        )
        .create(TopGun)
        .create(KellyM)
        .create(ValK)
        .create(AnthonyE)
        .create(TomS)
        .create(MegR)
        .create(TonyS)
        .create(JimC)
        .create(
            TomC.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Maverick"]}),
            KellyM.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Charlie"]}),
            ValK.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Iceman"]}),
            AnthonyE.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Goose"]}),
            TomS.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Viper"]}),
            MegR.relationship_to(TopGun, "ACTED_IN", properties={"roles": ["Carole"]}),
            TonyS.relationship_to(TopGun, "DIRECTED"),
            JimC.relationship_to(TopGun, "WROTE"),
        )
        .create(JerryMaguire)
        .create(ReneeZ)
        .create(KellyP)
        .create(JerryO)
        .create(JayM)
        .create(BonnieH)
        .create(ReginaK)
        .create(JonathanL)
        .create(CameronC)
        .create(
            TomC.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Jerry Maguire"]}),
            CubaG.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Rod Tidwell"]}),
            ReneeZ.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Dorothy Boyd"]}),
            KellyP.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Avery Bishop"]}),
            JerryO.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Frank Cushman"]}),
            JayM.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Bob Sugar"]}),
            BonnieH.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Laurel Boyd"]}),
            ReginaK.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Marcee Tidwell"]}),
            JonathanL.relationship_to(JerryMaguire, "ACTED_IN", properties={"roles": ["Ray Boyd"]}),
            CameronC.relationship_to(JerryMaguire, "DIRECTED"),
            CameronC.relationship_to(JerryMaguire, "PRODUCED"),
            CameronC.relationship_to(JerryMaguire, "WROTE"),
        )
        .create(StandByMe)
        .create(RiverP)
        .create(CoreyF)
        .create(WilW)
        .create(JohnC)
        .create(MarshallB)
        .create(
            WilW.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Gordie Lachance"]}),
            RiverP.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Chris Chambers"]}),
            JerryO.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Vern Tessio"]}),
            CoreyF.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Teddy Duchamp"]}),
            JohnC.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Denny Lachance"]}),
            KieferS.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Ace Merrill"]}),
            MarshallB.relationship_to(StandByMe, "ACTED_IN", properties={"roles": ["Mr. Lachance"]}),
            RobR.relationship_to(StandByMe, "DIRECTED"),
        )
        .create(AsGoodAsItGets)
        .create(HelenH)
        .create(GregK)
        .create(JamesB)
        .create(
            JackN.relationship_to(AsGoodAsItGets, "ACTED_IN", properties={"roles": ["Melvin Udall"]}),
            HelenH.relationship_to(AsGoodAsItGets, "ACTED_IN", properties={"roles": ["Carol Connelly"]}),
            GregK.relationship_to(AsGoodAsItGets, "ACTED_IN", properties={"roles": ["Simon Bishop"]}),
            CubaG.relationship_to(AsGoodAsItGets, "ACTED_IN", properties={"roles": ["Frank Sachs"]}),
            JamesB.relationship_to(AsGoodAsItGets, "DIRECTED"),
        )
        .create(WhatDreamsMayCome)
        .create(AnnabellaS)
        .create(MaxS)
        .create(WernerH)
        .create(Robin)
        .create(VincentW)
        .create(
            Robin.relationship_to(WhatDreamsMayCome, "ACTED_IN", properties={"roles": ["Chris Nielsen"]}),
            CubaG.relationship_to(WhatDreamsMayCome, "ACTED_IN", properties={"roles": ["Albert Lewis"]}),
            AnnabellaS.relationship_to(WhatDreamsMayCome, "ACTED_IN", properties={"roles": ["Annie Collins-Nielsen"]}),
            MaxS.relationship_to(WhatDreamsMayCome, "ACTED_IN", properties={"roles": ["The Tracker"]}),
            WernerH.relationship_to(WhatDreamsMayCome, "ACTED_IN", properties={"roles": ["The Face"]}),
            VincentW.relationship_to(WhatDreamsMayCome, "DIRECTED"),
        )
        .create(SnowFallingonCedars)
        .create(EthanH)
        .create(RickY)
        .create(JamesC)
        .create(ScottH)
        .create(
            EthanH.relationship_to(SnowFallingonCedars, "ACTED_IN", properties={"roles": ["Ishmael Chambers"]}),
            RickY.relationship_to(SnowFallingonCedars, "ACTED_IN", properties={"roles": ["Kazuo Miyamoto"]}),
            MaxS.relationship_to(SnowFallingonCedars, "ACTED_IN", properties={"roles": ["Nels Gudmundsson"]}),
            JamesC.relationship_to(SnowFallingonCedars, "ACTED_IN", properties={"roles": ["Judge Fielding"]}),
            ScottH.relationship_to(SnowFallingonCedars, "DIRECTED"),
        )
        .create(YouveGotMail)
        .create(ParkerP)
        .create(DaveC)
        .create(SteveZ)
        .create(TomH)
        .create(NoraE)
        .create(
            TomH.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["Joe Fox"]}),
            MegR.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["Kathleen Kelly"]}),
            GregK.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["Frank Navasky"]}),
            ParkerP.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["Patricia Eden"]}),
            DaveC.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["Kevin Jackson"]}),
            SteveZ.relationship_to(YouveGotMail, "ACTED_IN", properties={"roles": ["George Pappas"]}),
            NoraE.relationship_to(YouveGotMail, "DIRECTED"),
        )
        .create(SleeplessInSeattle)
        .create(RitaW)
        .create(BillPull)
        .create(VictorG)
        .create(RosieO)
        .create(
            TomH.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Sam Baldwin"]}),
            MegR.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Annie Reed"]}),
            RitaW.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Suzy"]}),
            BillPull.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Walter"]}),
            VictorG.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Greg"]}),
            RosieO.relationship_to(SleeplessInSeattle, "ACTED_IN", properties={"roles": ["Becky"]}),
            NoraE.relationship_to(SleeplessInSeattle, "DIRECTED"),
        )
        .create(JoeVersustheVolcano)
        .create(JohnS)
        .create(Nathan)
        .create(
            TomH.relationship_to(JoeVersustheVolcano, "ACTED_IN", properties={"roles": ["Joe Banks"]}),
            MegR.relationship_to(
                JoeVersustheVolcano,
                "ACTED_IN",
                properties={"roles": ["DeDe", "Angelica Graynamore", "Patricia Graynamore"]},
            ),
            Nathan.relationship_to(JoeVersustheVolcano, "ACTED_IN", properties={"roles": ["Baw"]}),
            JohnS.relationship_to(JoeVersustheVolcano, "DIRECTED"),
        )
        .create(WhenHarryMetSally)
        .create(BillyC)
        .create(CarrieF)
        .create(BrunoK)
        .create(
            BillyC.relationship_to(WhenHarryMetSally, "ACTED_IN", properties={"roles": ["Harry Burns"]}),
            MegR.relationship_to(WhenHarryMetSally, "ACTED_IN", properties={"roles": ["Sally Albright"]}),
            CarrieF.relationship_to(WhenHarryMetSally, "ACTED_IN", properties={"roles": ["Marie"]}),
            BrunoK.relationship_to(WhenHarryMetSally, "ACTED_IN", properties={"roles": ["Jess"]}),
            RobR.relationship_to(WhenHarryMetSally, "DIRECTED"),
            RobR.relationship_to(WhenHarryMetSally, "PRODUCED"),
            NoraE.relationship_to(WhenHarryMetSally, "PRODUCED"),
            NoraE.relationship_to(WhenHarryMetSally, "WROTE"),
        )
        .create(ThatThingYouDo)
        .create(LivT)
        .create(
            TomH.relationship_to(ThatThingYouDo, "ACTED_IN", properties={"roles": ["Mr. White"]}),
            LivT.relationship_to(ThatThingYouDo, "ACTED_IN", properties={"roles": ["Faye Dolan"]}),
            Charlize.relationship_to(ThatThingYouDo, "ACTED_IN", properties={"roles": ["Tina"]}),
            TomH.relationship_to(ThatThingYouDo, "DIRECTED"),
        )
        .create(TheReplacements)
        .create(Brooke)
        .create(Gene)
        .create(Orlando)
        .create(Howard)
        .create(
            Keanu.relationship_to(TheReplacements, "ACTED_IN", properties={"roles": ["Shane Falco"]}),
            Brooke.relationship_to(TheReplacements, "ACTED_IN", properties={"roles": ["Annabelle Farrell"]}),
            Gene.relationship_to(TheReplacements, "ACTED_IN", properties={"roles": ["Jimmy McGinty"]}),
            Orlando.relationship_to(TheReplacements, "ACTED_IN", properties={"roles": ["Clifford Franklin"]}),
            Howard.relationship_to(TheReplacements, "DIRECTED"),
        )
        .create(RescueDawn)
        .create(ChristianB)
        .create(ZachG)
        .create(
            MarshallB.relationship_to(RescueDawn, "ACTED_IN", properties={"roles": ["Admiral"]}),
            ChristianB.relationship_to(RescueDawn, "ACTED_IN", properties={"roles": ["Dieter Dengler"]}),
            ZachG.relationship_to(RescueDawn, "ACTED_IN", properties={"roles": ["Squad Leader"]}),
            SteveZ.relationship_to(RescueDawn, "ACTED_IN", properties={"roles": ["Duane"]}),
            WernerH.relationship_to(RescueDawn, "DIRECTED"),
        )
        .create(TheBirdcage)
        .create(MikeN)
        .create(
            Robin.relationship_to(TheBirdcage, "ACTED_IN", properties={"roles": ["Armand Goldman"]}),
            Nathan.relationship_to(TheBirdcage, "ACTED_IN", properties={"roles": ["Albert Goldman"]}),
            Gene.relationship_to(TheBirdcage, "ACTED_IN", properties={"roles": ["Sen. Kevin Keeley"]}),
            MikeN.relationship_to(TheBirdcage, "DIRECTED"),
        )
        .create(Unforgiven)
        .create(RichardH)
        .create(ClintE)
        .create(
            RichardH.relationship_to(Unforgiven, "ACTED_IN", properties={"roles": ["English Bob"]}),
            ClintE.relationship_to(Unforgiven, "ACTED_IN", properties={"roles": ["Bill Munny"]}),
            Gene.relationship_to(Unforgiven, "ACTED_IN", properties={"roles": ["Little Bill Daggett"]}),
            ClintE.relationship_to(Unforgiven, "DIRECTED"),
        )
        .create(JohnnyMnemonic)
        .create(Takeshi)
        .create(Dina)
        .create(IceT)
        .create(RobertL)
        .create(
            Keanu.relationship_to(JohnnyMnemonic, "ACTED_IN", properties={"roles": ["Johnny Mnemonic"]}),
            Takeshi.relationship_to(JohnnyMnemonic, "ACTED_IN", properties={"roles": ["Takahashi"]}),
            Dina.relationship_to(JohnnyMnemonic, "ACTED_IN", properties={"roles": ["Jane"]}),
            IceT.relationship_to(JohnnyMnemonic, "ACTED_IN", properties={"roles": ["J-Bone"]}),
            RobertL.relationship_to(JohnnyMnemonic, "DIRECTED"),
        )
        .create(CloudAtlas)
        .create(HalleB)
        .create(JimB)
        .create(TomT)
        .create(DavidMitchell)
        .create(StefanArndt)
        .create(
            TomH.relationship_to(
                CloudAtlas,
                "ACTED_IN",
                properties={"roles": ["Zachry", "Dr. Henry Goose", "Isaac Sachs", "Dermot Hoggins"]},
            ),
            Hugo.relationship_to(
                CloudAtlas,
                "ACTED_IN",
                properties={
                    "roles": [
                        "Bill Smoke",
                        "Haskell Moore",
                        "Tadeusz Kesselring",
                        "Nurse Noakes",
                        "Boardman Mephi",
                        "Old Georgie",
                    ]
                },
            ),
            HalleB.relationship_to(
                CloudAtlas, "ACTED_IN", properties={"roles": ["Luisa Rey", "Jocasta Ayrs", "Ovid", "Meronym"]}
            ),
            JimB.relationship_to(
                CloudAtlas, "ACTED_IN", properties={"roles": ["Vyvyan Ayrs", "Captain Molyneux", "Timothy Cavendish"]}
            ),
            TomT.relationship_to(CloudAtlas, "DIRECTED"),
            LillyW.relationship_to(CloudAtlas, "DIRECTED"),
            LanaW.relationship_to(CloudAtlas, "DIRECTED"),
            DavidMitchell.relationship_to(CloudAtlas, "WROTE"),
            StefanArndt.relationship_to(CloudAtlas, "PRODUCED"),
        )
        .create(TheDaVinciCode)
        .create(IanM)
        .create(AudreyT)
        .create(PaulB)
        .create(RonH)
        .create(
            TomH.relationship_to(TheDaVinciCode, "ACTED_IN", properties={"roles": ["Dr. Robert Langdon"]}),
            IanM.relationship_to(TheDaVinciCode, "ACTED_IN", properties={"roles": ["Sir Leight Teabing"]}),
            AudreyT.relationship_to(TheDaVinciCode, "ACTED_IN", properties={"roles": ["Sophie Neveu"]}),
            PaulB.relationship_to(TheDaVinciCode, "ACTED_IN", properties={"roles": ["Silas"]}),
            RonH.relationship_to(TheDaVinciCode, "DIRECTED"),
        )
        .create(VforVendetta)
        .create(NatalieP)
        .create(StephenR)
        .create(JohnH)
        .create(BenM)
        .create(
            Hugo.relationship_to(VforVendetta, "ACTED_IN", properties={"roles": ["V"]}),
            NatalieP.relationship_to(VforVendetta, "ACTED_IN", properties={"roles": ["Evey Hammond"]}),
            StephenR.relationship_to(VforVendetta, "ACTED_IN", properties={"roles": ["Eric Finch"]}),
            JohnH.relationship_to(VforVendetta, "ACTED_IN", properties={"roles": ["High Chancellor Adam Sutler"]}),
            BenM.relationship_to(VforVendetta, "ACTED_IN", properties={"roles": ["Dascomb"]}),
            JamesM.relationship_to(VforVendetta, "DIRECTED"),
            LillyW.relationship_to(VforVendetta, "PRODUCED"),
            LanaW.relationship_to(VforVendetta, "PRODUCED"),
            JoelS.relationship_to(VforVendetta, "PRODUCED"),
            LillyW.relationship_to(VforVendetta, "WROTE"),
            LanaW.relationship_to(VforVendetta, "WROTE"),
        )
        .create(SpeedRacer)
        .create(EmileH)
        .create(JohnG)
        .create(SusanS)
        .create(MatthewF)
        .create(ChristinaR)
        .create(Rain)
        .create(
            EmileH.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Speed Racer"]}),
            JohnG.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Pops"]}),
            SusanS.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Mom"]}),
            MatthewF.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Racer X"]}),
            ChristinaR.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Trixie"]}),
            Rain.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Taejo Togokahn"]}),
            BenM.relationship_to(SpeedRacer, "ACTED_IN", properties={"roles": ["Cass Jones"]}),
            LillyW.relationship_to(SpeedRacer, "DIRECTED"),
            LanaW.relationship_to(SpeedRacer, "DIRECTED"),
            LillyW.relationship_to(SpeedRacer, "WROTE"),
            LanaW.relationship_to(SpeedRacer, "WROTE"),
            JoelS.relationship_to(SpeedRacer, "PRODUCED"),
        )
        .create(NinjaAssassin)
        .create(NaomieH)
        .create(
            Rain.relationship_to(NinjaAssassin, "ACTED_IN", properties={"roles": ["Raizo"]}),
            NaomieH.relationship_to(NinjaAssassin, "ACTED_IN", properties={"roles": ["Mika Coretti"]}),
            RickY.relationship_to(NinjaAssassin, "ACTED_IN", properties={"roles": ["Takeshi"]}),
            BenM.relationship_to(NinjaAssassin, "ACTED_IN", properties={"roles": ["Ryan Maslow"]}),
            JamesM.relationship_to(NinjaAssassin, "DIRECTED"),
            LillyW.relationship_to(NinjaAssassin, "PRODUCED"),
            LanaW.relationship_to(NinjaAssassin, "PRODUCED"),
            JoelS.relationship_to(NinjaAssassin, "PRODUCED"),
        )
        .create(TheGreenMile)
        .create(MichaelD)
        .create(DavidM)
        .create(SamR)
        .create(GaryS)
        .create(PatriciaC)
        .create(FrankD)
        .create(
            TomH.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["Paul Edgecomb"]}),
            MichaelD.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["John Coffey"]}),
            DavidM.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ['Brutus "Brutal" Howell']}),
            BonnieH.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["Jan Edgecomb"]}),
            JamesC.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["Warden Hal Moores"]}),
            SamR.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ['"Wild Bill" Wharton']}),
            GaryS.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["Burt Hammersmith"]}),
            PatriciaC.relationship_to(TheGreenMile, "ACTED_IN", properties={"roles": ["Melinda Moores"]}),
            FrankD.relationship_to(TheGreenMile, "DIRECTED"),
        )
        .create(FrostNixon)
        .create(FrankL)
        .create(MichaelS)
        .create(OliverP)
        .create(
            FrankL.relationship_to(FrostNixon, "ACTED_IN", properties={"roles": ["Richard Nixon"]}),
            MichaelS.relationship_to(FrostNixon, "ACTED_IN", properties={"roles": ["David Frost"]}),
            KevinB.relationship_to(FrostNixon, "ACTED_IN", properties={"roles": ["Jack Brennan"]}),
            OliverP.relationship_to(FrostNixon, "ACTED_IN", properties={"roles": ["Bob Zelnick"]}),
            SamR.relationship_to(FrostNixon, "ACTED_IN", properties={"roles": ["James Reston, Jr."]}),
            RonH.relationship_to(FrostNixon, "DIRECTED"),
        )
        .create(Hoffa)
        .create(DannyD)
        .create(JohnR)
        .create(
            JackN.relationship_to(Hoffa, "ACTED_IN", properties={"roles": ["Hoffa"]}),
            DannyD.relationship_to(Hoffa, "ACTED_IN", properties={"roles": ['Robert "Bobby" Ciaro']}),
            JTW.relationship_to(Hoffa, "ACTED_IN", properties={"roles": ["Frank Fitzsimmons"]}),
            JohnR.relationship_to(Hoffa, "ACTED_IN", properties={"roles": ['Peter "Pete" Connelly']}),
            DannyD.relationship_to(Hoffa, "DIRECTED"),
        )
        .create(Apollo13)
        .create(EdH)
        .create(BillPax)
        .create(
            TomH.relationship_to(Apollo13, "ACTED_IN", properties={"roles": ["Jim Lovell"]}),
            KevinB.relationship_to(Apollo13, "ACTED_IN", properties={"roles": ["Jack Swigert"]}),
            EdH.relationship_to(Apollo13, "ACTED_IN", properties={"roles": ["Gene Kranz"]}),
            BillPax.relationship_to(Apollo13, "ACTED_IN", properties={"roles": ["Fred Haise"]}),
            GaryS.relationship_to(Apollo13, "ACTED_IN", properties={"roles": ["Ken Mattingly"]}),
            RonH.relationship_to(Apollo13, "DIRECTED"),
        )
        .create(Twister)
        .create(PhilipH)
        .create(JanB)
        .create(
            BillPax.relationship_to(Twister, "ACTED_IN", properties={"roles": ["Bill Harding"]}),
            HelenH.relationship_to(Twister, "ACTED_IN", properties={"roles": ["Dr. Jo Harding"]}),
            ZachG.relationship_to(Twister, "ACTED_IN", properties={"roles": ["Eddie"]}),
            PhilipH.relationship_to(Twister, "ACTED_IN", properties={"roles": ['Dustin "Dusty" Davis']}),
            JanB.relationship_to(Twister, "DIRECTED"),
        )
        .create(CastAway)
        .create(RobertZ)
        .create(
            TomH.relationship_to(CastAway, "ACTED_IN", properties={"roles": ["Chuck Noland"]}),
            HelenH.relationship_to(CastAway, "ACTED_IN", properties={"roles": ["Kelly Frears"]}),
            RobertZ.relationship_to(CastAway, "DIRECTED"),
        )
        .create(OneFlewOvertheCuckoosNest)
        .create(MilosF)
        .create(
            JackN.relationship_to(OneFlewOvertheCuckoosNest, "ACTED_IN", properties={"roles": ["Randle McMurphy"]}),
            DannyD.relationship_to(OneFlewOvertheCuckoosNest, "ACTED_IN", properties={"roles": ["Martini"]}),
            MilosF.relationship_to(OneFlewOvertheCuckoosNest, "DIRECTED"),
        )
        .create(SomethingsGottaGive)
        .create(DianeK)
        .create(NancyM)
        .create(
            JackN.relationship_to(SomethingsGottaGive, "ACTED_IN", properties={"roles": ["Harry Sanborn"]}),
            DianeK.relationship_to(SomethingsGottaGive, "ACTED_IN", properties={"roles": ["Erica Barry"]}),
            Keanu.relationship_to(SomethingsGottaGive, "ACTED_IN", properties={"roles": ["Julian Mercer"]}),
            NancyM.relationship_to(SomethingsGottaGive, "DIRECTED"),
            NancyM.relationship_to(SomethingsGottaGive, "PRODUCED"),
            NancyM.relationship_to(SomethingsGottaGive, "WROTE"),
        )
        .create(BicentennialMan)
        .create(ChrisC)
        .create(
            Robin.relationship_to(BicentennialMan, "ACTED_IN", properties={"roles": ["Andrew Marin"]}),
            OliverP.relationship_to(BicentennialMan, "ACTED_IN", properties={"roles": ["Rupert Burns"]}),
            ChrisC.relationship_to(BicentennialMan, "DIRECTED"),
        )
        .create(CharlieWilsonsWar)
        .create(JuliaR)
        .create(
            TomH.relationship_to(CharlieWilsonsWar, "ACTED_IN", properties={"roles": ["Rep. Charlie Wilson"]}),
            JuliaR.relationship_to(CharlieWilsonsWar, "ACTED_IN", properties={"roles": ["Joanne Herring"]}),
            PhilipH.relationship_to(CharlieWilsonsWar, "ACTED_IN", properties={"roles": ["Gust Avrakotos"]}),
            MikeN.relationship_to(CharlieWilsonsWar, "DIRECTED"),
        )
        .create(ThePolarExpress)
        .create(
            TomH.relationship_to(
                ThePolarExpress,
                "ACTED_IN",
                properties={"roles": ["Hero Boy", "Father", "Conductor", "Hobo", "Scrooge", "Santa Claus"]},
            ),
            RobertZ.relationship_to(ThePolarExpress, "DIRECTED"),
        )
        .create(ALeagueofTheirOwn)
        .create(Madonna)
        .create(GeenaD)
        .create(LoriP)
        .create(PennyM)
        .create(
            TomH.relationship_to(ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ["Jimmy Dugan"]}),
            GeenaD.relationship_to(ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ["Dottie Hinson"]}),
            LoriP.relationship_to(ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ["Kit Keller"]}),
            RosieO.relationship_to(ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ["Doris Murphy"]}),
            Madonna.relationship_to(
                ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ['"All the Way" Mae Mordabito']}
            ),
            BillPax.relationship_to(ALeagueofTheirOwn, "ACTED_IN", properties={"roles": ["Bob Hinson"]}),
            PennyM.relationship_to(ALeagueofTheirOwn, "DIRECTED"),
        )
        .create(PaulBlythe)
        .create(AngelaScope)
        .create(JessicaThompson)
        .create(JamesThompson)
        .create(
            JessicaThompson.relationship_to(
                CloudAtlas, "REVIEWED", properties={"summary": "An amazing journey", "rating": 95}
            ),
            JessicaThompson.relationship_to(
                TheReplacements, "REVIEWED", properties={"summary": "Silly, but fun", "rating": 65}
            ),
            JamesThompson.relationship_to(
                TheReplacements, "REVIEWED", properties={"summary": "The coolest football movie ever", "rating": 100}
            ),
            AngelaScope.relationship_to(
                TheReplacements, "REVIEWED", properties={"summary": "Pretty funny at times", "rating": 62}
            ),
            JessicaThompson.relationship_to(
                Unforgiven, "REVIEWED", properties={"summary": "Dark, but compelling", "rating": 85}
            ),
            JessicaThompson.relationship_to(
                TheBirdcage,
                "REVIEWED",
                properties={
                    "summary": "Slapstick redeemed only by the Robin Williams and Gene Hackman's stellar performances",
                    "rating": 45,
                },
            ),
            JessicaThompson.relationship_to(
                TheDaVinciCode, "REVIEWED", properties={"summary": "A solid romp", "rating": 68}
            ),
            JamesThompson.relationship_to(
                TheDaVinciCode, "REVIEWED", properties={"summary": "Fun, but a little far fetched", "rating": 65}
            ),
            JessicaThompson.relationship_to(
                JerryMaguire, "REVIEWED", properties={"summary": "You had me at Jerry", "rating": 92}
            ),
        )
        .build()
    )


def keanu_details() -> Statement:
    """Return the name and birth year stored for Keanu Reeves."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    return match(keanu).returning(keanu["name"].alias("name"), keanu["born"].alias("born")).build()


def first_five_people() -> Statement:
    """Return the first five person nodes."""
    people = node("Person", name="people")
    return match(people).returning(people).limit(5).build()


def people_born_in_the_eighties() -> Statement:
    """Return the people born between 1980 and 1989, newest first."""
    person = node("Person", name="bornInEighties")
    return (
        match(person)
        .where((person["born"] >= 1980) & (person["born"] < 1990))
        .returning(person["name"].alias("name"), person["born"].alias("born"))
        .order_by(desc(name("born")))
        .build()
    )


def film_director() -> Statement:
    """Return the director of The Matrix."""
    movie = node("Movie", name="m", properties={"title": "The Matrix"})
    person = node("Person", name="p")
    directed = movie.relationship_from(person, "DIRECTED", name="d")
    return match(directed).returning(person["name"].alias("director")).build()


def tom_hanks_credits() -> Statement:
    """Return the type and film title of every relationship out of Tom Hanks."""
    tom = node("Person", name="tom", properties={"name": "Tom Hanks"})
    movie = node("Movie", name="m")
    return (
        match(tom.relationship_to(movie, name="r"))
        .returning(type_(name("r")).alias("type"), movie["title"].alias("movie"))
        .build()
    )


def tom_hanks_other_credits() -> Statement:
    """Return the type and film title of every relationship out of Tom Hanks that is not ACTED_IN."""
    tom = node("Person", properties={"name": "Tom Hanks"})
    movie = node("Movie", name="m")
    return (
        match(tom.relationship_to(movie, ~label("ACTED_IN"), name="r"))
        .returning(type_(name("r")).alias("type"), movie["title"].alias("movies"))
        .build()
    )


def colleagues_two_hops() -> Statement:
    """Return the people exactly two relationships away from Tom Hanks."""
    tom = node("Person", name="tom", properties={"name": "Tom Hanks"})
    colleagues = node("Person", name="colleagues")
    chain = tom.relationship_with(colleagues, quantifier=Quantifier.exactly(2))
    return (
        match(chain)
        .returning(colleagues["name"].alias("name"), colleagues["born"].alias("bornIn"))
        .distinct()
        .order_by(name("bornIn"))
        .limit(5)
        .build()
    )


def colleagues_up_to_four_hops() -> Statement:
    """Return the people one to four relationships away from Tom Hanks."""
    person = node("Person", name="p", properties={"name": "Tom Hanks"})
    colleagues = node("Person", name="colleagues")
    chain = person.relationship_with(colleagues, quantifier=Quantifier.between(1, 4))
    return (
        match(chain)
        .returning(colleagues["name"].alias("name"), colleagues["born"].alias("bornIn"))
        .distinct()
        .order_by(name("bornIn"), name("name"))
        .limit(5)
        .build()
    )


def shortest_paths_between_actors() -> Statement:
    """Count and measure every shortest path between Keanu Reeves and Tom Cruise."""
    keanu = node("Person", properties={"name": "Keanu Reeves"})
    tom = node("Person", properties={"name": "Tom Cruise"})
    chain = keanu.relationship_with(tom, quantifier=Quantifier.one_or_more())
    path = name("p")
    return (
        match(path_phrase(chain, variable=path, selector=all_shortest()))
        .returning(count(path).alias("pathCount"), fn("length", path).alias("pathLength"))
        .build()
    )


def recommended_co_actors() -> Statement:
    """Recommend actors who shared a second film with Keanu Reeves' co-actors."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    movie = node("Movie", name="m")
    co_actors = node("Person", name="coActors")
    second_movie = node("Movie", name="m2")
    coco_actors = node("Person", name="cocoActors")
    first = keanu.relationship_to(movie, "ACTED_IN").relationship_from(co_actors, "ACTED_IN")
    second = node(name="coActors").relationship_to(second_movie, "ACTED_IN").relationship_from(coco_actors, "ACTED_IN")
    exclusion = (
        node(name="keanu").relationship_to(node(), "ACTED_IN").relationship_from(node(name="cocoActors"), "ACTED_IN")
    )
    return (
        match(first, second)
        .where(~path_pattern(exclusion) & (name("keanu") != name("cocoActors")))
        .returning(coco_actors["name"].alias("recommended"), count(coco_actors).alias("strength"))
        .order_by(desc(name("strength")))
        .limit(7)
        .build()
    )


def shared_film_co_actors() -> Statement:
    """Return the actors who share both a film with Keanu Reeves and one with Tom Hanks."""
    keanu = node("Person", properties={"name": "Keanu Reeves"})
    movie = node("Movie")
    co_actor = node("Person", name="coActor")
    tom = node("Person", properties={"name": "Tom Hanks"})
    first = keanu.relationship_to(movie, "ACTED_IN").relationship_from(co_actor, "ACTED_IN")
    second = node(name="coActor").relationship_to(node("Movie"), "ACTED_IN").relationship_from(tom, "ACTED_IN")
    return match(first, second).returning(co_actor["name"].alias("coActor")).distinct().build()


def delete_all_nodes() -> Statement:
    """Delete every node and its relationships."""
    return match(node(name="n")).detach_delete(name("n")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "queries/basic#setup_movie_graph": setup_movie_graph,
    "queries/basic#keanu_details": keanu_details,
    "queries/basic#first_five_people": first_five_people,
    "queries/basic#people_born_in_the_eighties": people_born_in_the_eighties,
    "queries/basic#film_director": film_director,
    "queries/basic#tom_hanks_credits": tom_hanks_credits,
    "queries/basic#tom_hanks_other_credits": tom_hanks_other_credits,
    "queries/basic#colleagues_two_hops": colleagues_two_hops,
    "queries/basic#colleagues_up_to_four_hops": colleagues_up_to_four_hops,
    "queries/basic#shortest_paths_between_actors": shortest_paths_between_actors,
    "queries/basic#recommended_co_actors": recommended_co_actors,
    "queries/basic#shared_film_co_actors": shared_film_co_actors,
    "queries/basic#delete_all_nodes": delete_all_nodes,
}
