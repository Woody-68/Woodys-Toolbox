# Event map

A gramplet for Gramps 5.2, 6.0 and 6.1. It shows all events of the active person on a map and joins them with a line, so you can follow the path of a life.

## Where to find it

Open a view with people, for example Relationships. Right-click the bar of the gramplets at the bottom or side, choose "Add a gramplet" and then **Event map**. If you use the add-on "Modern view", the map is added to the bottom bar on first use.

## How to use it

* **Include family** also shows the events of partners and children
* Click an event in the list: the map moves to this place
* **Show all events** zooms the map so that you see everything again

## Good to know

* Places need coordinates. If a place has none, the map uses those of the place above it, for example the village of a house. Events without any coordinates are counted below the map.
* The map pictures come from the internet, just like in the Geography view of Gramps.
* The map needs the library osmgpsmap. It is part of the Gramps package for Windows. On Linux you may have to install the package `gir1.2-osmgpsmap-1.0`.
* The gramplet does not change your family tree.

## Languages

English and German, plus French, Dutch, Polish, Czech, Italian, Spanish, Swedish, Danish, Norwegian, Finnish, Icelandic, Portuguese, Hungarian and Slovenian. The add-on follows the language of Gramps. The translations were made with the help of Claude (AI) and have not been checked by native speakers. Corrections are welcome: the texts are in the folder `po`.

## Help and questions

Please ask in the Gramps forum: <https://gramps.discourse.group/t/10442>

## License

GNU General Public License, version 2 or later. See the file `COPYING`. There is no warranty.

Authors: Stefan Fleischmann, with the help of Claude (Anthropic)
