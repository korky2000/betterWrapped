# betterWrapped
i knew spotify was messing up the data so i made this guy

Requirements

Python 3.10+

Pip (Python package manager)

Python libraries:

pandas

matplotlib

Pillow

rich

Installing Python
Windows

Download Python from python.org

Check “Add Python to PATH” during installation

Verify installation:

python --version
pip --version
macOS
brew install python
python3 --version
pip3 --version
Linux
sudo apt update
sudo apt install python3 python3-pip
python3 --version
pip3 --version
Installing Required Libraries
pip install pandas matplotlib Pillow rich

Or on Linux/macOS:

pip3 install pandas matplotlib Pillow rich

How to use

Place your Spotify Streaming History JSON files in the same folder as the script. Check out how to get that information here https://support.stats.fm/docs/import/spotify-import/ 

Filenames should look like:

Streaming_History_0.json
Streaming_History_1.json

or something like that

Run the script:

python wrapped_from_history.py

or

python3 wrapped_from_history.py

Commands in command line interface:

Command	Description
artist [YEAR] [N]	Top N artists in YEAR (default N=5)
song [YEAR] [N]	Top N songs in YEAR
album [YEAR] [N]	Top N albums in YEAR
artist [MONTH] [YEAR] [N]	Top N artists in a specific month/year
`alltime artist	song	album [N]`	Top N all-time
wrapped [YEAR] [N]	Generate Wrapped-style PNG with top N artists/songs/albums
generate_graphs [YEAR]	Save minutes listened and top artists graphs
open <path>	Open a file with the default system viewer
help	Show command instructions
exit	Exit the program
Output

Graphs are saved in: ./graphs/

Wrapped card PNGs are saved in: ./wrapped_cards/

Other stuff

The script automatically detects all Streaming_History_*.json files in the folder

Default top N items is 5 if not specified

Works on Windows, macOS, and Linux

