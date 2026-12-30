# Parish Register Assistant

An add-on for Gramps 5.2, 6.0 and 6.1. It brings tables of baptisms, marriages and deaths into your family tree. You see the page of the church book next to the table, so you can compare every row with the original.

The add-on contains two tools. You find both in Gramps under **Tools → Woodys Toolbox**:

* **Parish Register Assistant**: enter or import church register tables
* **Find duplicate people**: look for people who are in your family tree twice

## Before you start

**Make a backup of your family tree first** (Family Trees → Make Backup). The tools write to your database. You can undo a run with Edit → Undo, but a backup is the safe way.

## Parish Register Assistant

1. **Open a table.** CSV files, Excel workbooks (.xlsx) and OpenOffice/LibreOffice tables (.ods) can be read. You can also start with an empty table and type in the entries yourself.
2. **Choose the page images.** This can be a folder with pictures or, on Windows, a PDF file. The matching page is shown for each row.
3. **Check the columns.** The assistant suggests where each column goes in Gramps. You can change this.
4. **Match families and people.** The assistant compares each row with your family tree and with the other rows. It shows a score and the reasons for each suggestion. You decide what is linked.
5. **Write to Gramps.** The assistant creates people, families, events, places, sources and citations. It can attach the page images as well.

Rows that were written before are recognized and skipped. Doubtful cases go to the list "To review".

The column names of the tables are German (for example `Kind: Vorname`, `Vater: Beruf`). This is on purpose, so that existing tables keep working. The window explains each column in your language. What is written to the family tree also uses some German words, such as the event type "Bemerkung" (remark).

### Reading a house book

The button "House book …" reads a prepared Excel table with house owners and house transfers from a land register. It was made for one specific land register, so it needs exactly that table layout.

## Find duplicate people

The tool compares the people in your family tree: names, dates, places, spouses, parents, grandparents and godparents. You see both people side by side and decide whether they are the same. Merging uses the normal Gramps merge.

Pairs that you mark as "not the same" are remembered and not shown again.

## Languages

The program is written in English and fully translated into German. There are also Czech, Danish, Dutch, Finnish, French, Hungarian, Icelandic, Italian, Norwegian, Polish, Portuguese, Slovenian, Spanish and Swedish. In these languages some newer texts still appear in English. The translations were made with the help of Claude (AI) and have not been checked by native speakers. Corrections are welcome: the texts are in the folder `po`.

## Help and questions

Please ask in the Gramps forum: <https://gramps.discourse.group/t/10442>

## License

GNU General Public License, version 2 or later. See the file `COPYING`. There is no warranty, and the author is not liable for lost data.

Authors: Stefan Fleischmann, with the help of Claude (Anthropic)
