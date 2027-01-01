# -*- coding: UTF-8 -*-
"""Interface tests (FUN-xx of docs/SDD-TESTES.md): the Spotify window, the
settings panel and the shortcuts, with real wxPython and the Spotify mock.

Run:  python tests/test_gui.py"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from _guiapp import (  # noqa: E402
	MOCK, RECORD, VK_LEFT, VK_RIGHT, SpotifyNVDA, activate, userSelect, childNodes, childTexts, click, closeWindow, config,
	findTop, gui, mainDialog, nativeKey, newPlugin, pump, settingsPanel, signInThroughWindow, spokenSince,
	topTexts, useBrowser, waitSpoken, wx,
)
import _helpers  # noqa: E402
import nvda_stubs  # noqa: E402
from _results import Recorder  # noqa: E402
import mock_spotify  # noqa: E402
from mock_spotify import TRACKS  # noqa: E402

R = Recorder("interface (test_gui)")


class FakeChoice:
	"""Replaces wx.SingleChoiceDialog (modal) during the tests."""
	answer = wx.ID_OK
	selection = 0
	shown = []

	def __init__(self, parent, message, caption, choices):
		FakeChoice.shown.append((message, caption, list(choices)))

	def ShowModal(self):
		return FakeChoice.answer

	def GetSelection(self):
		if isinstance(FakeChoice.selection, str):
			return FakeChoice.shown[-1][2].index(FakeChoice.selection)
		return FakeChoice.selection

	def Destroy(self):
		pass


def run():
	plugin = newPlugin()

	# -- window before signing in ------------------------------------------------------
	plugin.openWindow()
	dlg = mainDialog.SpotifyDialog._instance
	R.check("FUN-13 NVDA+Alt+P / Tools menu opens the Spotify window", dlg is not None and dlg.IsShown())
	R.check("FUN-13 status says not signed in", dlg.statusEdit.GetValue().startswith("Not signed in"), dlg.statusEdit.GetValue())
	R.check("FUN-13 sign in shown, sign out hidden", dlg.signInButton.IsShown() and not dlg.signOutButton.IsShown())
	R.check("FUN-13 search and actions disabled without account", not dlg.searchEdit.IsEnabled() and not dlg.playButton.IsEnabled())
	plugin.openWindow()
	R.check("FUN-13 opening again reuses the same window", mainDialog.SpotifyDialog._instance is dlg)

	# -- no Client ID ------------------------------------------------------------------
	config.conf["SpotifyNVDA"]["clientId"] = ""
	nBoxes = len(RECORD["messageBoxes"])
	nSettings = len(RECORD["settingsOpened"])
	dlg.onSignIn(None)
	R.check("FUN-01 without Client ID explains and opens the settings", len(RECORD["messageBoxes"]) == nBoxes + 1 and "Client ID" in RECORD["messageBoxes"][-1] and len(RECORD["settingsOpened"]) == nSettings + 1)
	config.conf["SpotifyNVDA"]["clientId"] = mock_spotify.CLIENT_ID

	# -- denied --------------------------------------------------------------------------
	useBrowser("deny")
	n = len(nvda_stubs.spoken())
	dlg.onSignIn(None)
	R.check("FUN-01 denied sign-in is announced", waitSpoken(n, lambda s: "did not authorize" in s), spokenSince(n))
	pump(lambda: dlg._signInCancel is None)
	R.check("FUN-01 still signed out after denying", not plugin.service.signedIn)

	# -- cancel ----------------------------------------------------------------------------
	useBrowser("nothing")
	n = len(nvda_stubs.spoken())
	dlg.onSignIn(None)
	R.check("FUN-01 sign-in button becomes Cancel sign-in while waiting", dlg.signInButton.GetLabel() == "Cancel sign-&in", dlg.signInButton.GetLabel())
	R.check("FUN-01 waiting state in the status", dlg.statusEdit.GetValue().startswith("Waiting for the sign-in"), dlg.statusEdit.GetValue())
	dlg.onSignIn(None)  # cancel
	R.check("FUN-01 cancelling is announced", waitSpoken(n, lambda s: s == "Sign-in cancelled."), spokenSince(n))
	pump(lambda: dlg._signInCancel is None)
	R.check("FUN-01 button back to Sign in after cancelling", dlg.signInButton.GetLabel() == "Sign &in with Spotify", dlg.signInButton.GetLabel())
	closeWindow()

	# -- sign in -----------------------------------------------------------------------------
	dlg = signInThroughWindow(plugin)
	R.check("FUN-01 signed in through the window", plugin.service.signedIn)
	R.check("FUN-01 sign-in announced with the user name", "Signed in to Spotify as Wellington" in nvda_stubs.spoken(), nvda_stubs.spoken()[-3:])
	R.check("FUN-01 status shows the user name", dlg.statusEdit.GetValue() == "Signed in as Wellington", dlg.statusEdit.GetValue())
	R.check("RF-09 sign out shown after signing in", dlg.signOutButton.IsShown() and not dlg.signInButton.IsShown())
	R.check("FUN-03 my playlists listed after signing in", dlg.listKind == "myPlaylists" and len(topTexts(dlg)) == 56, len(topTexts(dlg)))
	R.check("FUN-03 list label says what and how many", dlg.resultsLabel.GetLabel() == "&Results: my playlists (56)", dlg.resultsLabel.GetLabel())
	R.check("FUN-03 playlist line has name, owner and songs", topTexts(dlg)[1] == "Playlist 1 - Wellington, 1 songs", topTexts(dlg)[:2])
	R.check("FUN-28 Liked Songs comes first in my playlists", topTexts(dlg)[0] == "Liked Songs", topTexts(dlg)[:1])
	R.check("FUN-06 Add to playlist disabled for playlists", not dlg.addButton.IsEnabled())

	# -- stays signed in (new plugin = NVDA restarted) -------------------------------------------
	closeWindow()
	store = plugin.service.store
	plugin2 = SpotifyNVDA.GlobalPlugin()
	plugin2.service = _helpers.makeService(_helpers.loadCore(), configPath=os.path.dirname(store.path))
	R.check("FUN-02 still signed in after restarting NVDA", plugin2.service.signedIn)
	plugin2.openWindow()
	d2 = mainDialog.SpotifyDialog._instance
	pump(lambda: d2.listKind == "myPlaylists")
	R.check("FUN-02 window opens signed in, with the playlists", d2.statusEdit.GetValue().startswith("Signed in as") and len(topTexts(d2)) == 56)
	closeWindow()
	plugin2.terminate()
	R.check("FUN-15 terminate releases the settings panel", settingsPanel.SpotifySettingsPanel.plugin is None)
	# In NVDA there is a single plugin; here the first one is still in use.
	settingsPanel.SpotifySettingsPanel.plugin = plugin
	plugin.openWindow()
	dlg = mainDialog.SpotifyDialog._instance
	pump(lambda: dlg.listKind == "myPlaylists")

	# -- search songs and play --------------------------------------------------------------------
	dlg.searchEdit.SetValue("")
	n = len(nvda_stubs.spoken())
	dlg.onSearch(None)
	R.check("FUN-07 empty search asks what to search", spokenSince(n) == ["Type what you want to search for."], spokenSince(n))
	dlg.searchEdit.SetValue("ipanema")
	dlg.kindChoice.SetSelection(mainDialog.KIND_TRACK)
	n = len(nvda_stubs.spoken())
	dlg.onSearch(None)
	pump(lambda: dlg.listKind == "tracks")
	R.check("FUN-07 song search fills the list", topTexts(dlg) == ["Garota de Ipanema, by Tom Jobim, album Getz/Gilberto"], topTexts(dlg))
	R.check("FUN-07 result count announced", waitSpoken(n, lambda s: s == "Results: songs found (1)"), spokenSince(n))
	R.check("FUN-06 Add to playlist enabled for a song", dlg.addButton.IsEnabled())
	n = len(nvda_stubs.spoken())
	dlg.searchEdit.SetValue("nothing-like-this")
	dlg.onSearch(None)
	R.check("FUN-07 nothing found announced", waitSpoken(n, lambda s: s == "Nothing found."), spokenSince(n))
	dlg.searchEdit.SetValue("ipanema")
	dlg.onSearch(None)
	pump(lambda: len(topTexts(dlg)) == 1)

	n = len(nvda_stubs.spoken())
	activate(dlg)
	R.check("FUN-04 Enter on a song plays it", waitSpoken(n, lambda s: s == "Playing Garota de Ipanema") and MOCK.player and MOCK.player["item"]["id"] == TRACKS[0]["id"], spokenSince(n))
	R.check("FUN-04 plays on the computer", MOCK.activeDevice() and MOCK.activeDevice()["id"] == "dev-computer")

	# -- play/pause button ----------------------------------------------------------------------
	n = len(nvda_stubs.spoken())
	R.check("FUN-26 after Enter the single button is Play/pause again", dlg.playButton.GetLabel() == "&Play/pause", dlg.playButton.GetLabel())
	click(dlg.playButton)
	R.check("FUN-05 Play/pause button pauses", waitSpoken(n, lambda s: s == "Paused") and not MOCK.player["is_playing"], spokenSince(n))
	n = len(nvda_stubs.spoken())
	click(dlg.playButton)
	R.check("FUN-05 Play/pause button plays again", waitSpoken(n, lambda s: s == "Playing") and MOCK.player["is_playing"], spokenSince(n))

	# -- add to playlist -------------------------------------------------------------------------
	original = mainDialog.wx.SingleChoiceDialog
	mainDialog.wx.SingleChoiceDialog = FakeChoice
	try:
		FakeChoice.shown.clear()
		FakeChoice.selection = "Playlist 1"
		n = len(nvda_stubs.spoken())
		click(dlg.addButton)
		ok = waitSpoken(n, lambda s: s == "Garota de Ipanema added to Playlist 1")
		R.check("FUN-06 Add to playlist adds the song", ok and TRACKS[0]["uri"] in MOCK.playlists[0]["tracks_added"], spokenSince(n))
		R.check("FUN-06 only the user's own playlists are offered", FakeChoice.shown and "Playlist 5" not in FakeChoice.shown[0][2] and "Playlist 4" in FakeChoice.shown[0][2])
		FakeChoice.answer = wx.ID_CANCEL
		before = list(MOCK.playlists[0]["tracks_added"])
		click(dlg.addButton)
		pump(timeout=0.5)
		R.check("FUN-06 cancelling the choice adds nothing", MOCK.playlists[0]["tracks_added"] == before)
		FakeChoice.answer = wx.ID_OK
	finally:
		mainDialog.wx.SingleChoiceDialog = original

	# -- new playlist ----------------------------------------------------------------------------
	npd = mainDialog.NewPlaylistDialog(dlg, "Garota de Ipanema, by Tom Jobim")
	nBoxes = len(RECORD["messageBoxes"])
	npd.onOk(wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK))
	R.check("FUN-06 empty playlist name is refused", len(RECORD["messageBoxes"]) == nBoxes + 1 and "name" in RECORD["messageBoxes"][-1])
	R.check("FUN-06 new playlist offers to add the selected song (checked)", npd.addSongCheck is not None and npd.addSongCheck.GetValue())
	npd.Destroy()

	def fakeShowModal(self):
		self.nameEdit.SetValue("Bossa NVDA")
		self.descriptionEdit.SetValue("criada pelo teste")
		self.publicCheck.SetValue(True)
		return wx.ID_OK

	originalShow = mainDialog.NewPlaylistDialog.ShowModal
	mainDialog.NewPlaylistDialog.ShowModal = fakeShowModal
	try:
		n = len(nvda_stubs.spoken())
		click(dlg.newPlaylistButton)
		ok = waitSpoken(n, lambda s: s == "Playlist Bossa NVDA created")
		created = [p for p in MOCK.playlists if p["name"] == "Bossa NVDA"]
		R.check("FUN-06 New playlist creates it", ok and created and created[0]["public"] is True and created[0]["description"] == "criada pelo teste", spokenSince(n))
		R.check("FUN-06 selected song added to the new playlist", created and created[0]["tracks_added"] == [TRACKS[0]["uri"]])
	finally:
		mainDialog.NewPlaylistDialog.ShowModal = originalShow

	# -- search playlists and play -------------------------------------------------------------------
	dlg.searchEdit.SetValue("Playlist 3")
	dlg.kindChoice.SetSelection(mainDialog.KIND_PLAYLIST)
	dlg.onSearch(None)
	pump(lambda: dlg.listKind == "playlists")
	R.check("FUN-08 playlist search fills the list", topTexts(dlg) and topTexts(dlg)[0].startswith("Playlist 3"), topTexts(dlg)[:3])
	R.check("FUN-26 after a search the button offers the result: Play <name>", dlg.playButton.GetLabel() == "&Play Playlist 3", dlg.playButton.GetLabel())
	n = len(nvda_stubs.spoken())
	click(dlg.playButton)
	R.check("FUN-04 Play button plays the playlist", waitSpoken(n, lambda s: s == "Playing Playlist 3") and MOCK.player["context"]["uri"] == "spotify:playlist:p0000003", spokenSince(n))
	n = len(nvda_stubs.spoken())
	click(dlg.myPlaylistsButton)
	R.check("FUN-03 My playlists button lists them again", waitSpoken(n, lambda s: s.startswith("Results: my playlists")) and dlg.listKind == "myPlaylists", spokenSince(n))
	R.check("FUN-26 listing the playlists keeps the button as Play/pause", dlg.playButton.GetLabel() == "&Play/pause", dlg.playButton.GetLabel())
	userSelect(dlg, findTop(dlg, "Playlist 2 "))
	R.check("FUN-26 moving to an item turns the button into Play <name>", dlg.playButton.GetLabel() == "&Play Playlist 2", dlg.playButton.GetLabel())
	dlg.select(findTop(dlg, "Playlist 1 "))

	# -- tree: songs inside the playlists (1.2.0) ----------------------------------------------------
	tree = dlg.resultsTree
	pump(lambda: dlg.listKind == "myPlaylists" and len(topTexts(dlg)) >= 56)
	p3 = findTop(dlg, "Playlist 3 ")
	R.check("FUN-20 playlists are expandable branches", p3 is not None and tree.ItemHasChildren(p3) and not tree.IsExpanded(p3))
	tree.SelectItem(p3)
	n = len(nvda_stubs.spoken())
	nativeKey(dlg, VK_RIGHT)
	ok = pump(lambda: tree.GetItemData(p3).get("loaded"))
	expectedP3 = ["%s, by %s, album %s" % (t["name"], t["artists"][0]["name"], t["album"]["name"]) for t in (e["item"] for e in MOCK.playlists[[p["id"] for p in MOCK.playlists].index("p0000003")]["entries"])]
	R.check("FUN-20 Right arrow opens the playlist and shows its songs in order", ok and tree.IsExpanded(p3) and childTexts(dlg, p3) == expectedP3, childTexts(dlg, p3))
	R.check("FUN-20 number of songs announced", waitSpoken(n, lambda s: s == "3 songs"), spokenSince(n))
	nativeKey(dlg, VK_LEFT)
	R.check("FUN-20 Left arrow closes the playlist", not tree.IsExpanded(p3))
	tree.Expand(p3)
	first = childNodes(dlg, p3)[0]
	tree.SelectItem(first)
	R.check("FUN-20 a song in a playlist can be played, added, sorted; not deleted", dlg.playButton.IsEnabled() and dlg.addButton.IsEnabled() and dlg.sortButton.IsEnabled() and not dlg.deleteButton.IsEnabled())
	n = len(nvda_stubs.spoken())
	activate(dlg)
	song = tree.GetItemData(first)["item"]
	R.check("FUN-20 Enter on a song plays the playlist from that song", waitSpoken(n, lambda s: s == "Playing " + song["name"]) and MOCK.player["context"]["uri"] == "spotify:playlist:p0000003" and MOCK.player["item"]["uri"] == song["uri"], (spokenSince(n), MOCK.player))
	requestsBefore = len([r for r in MOCK.requests if r["path"] == "/v1/playlists/p0000003/items"])
	tree.Collapse(p3)
	tree.Expand(p3)
	pump(timeout=0.3)
	R.check("FUN-20 songs are read once (cache)", len([r for r in MOCK.requests if r["path"] == "/v1/playlists/p0000003/items"]) == requestsBefore)

	p2 = findTop(dlg, "Playlist 2 ")
	tree.SelectItem(p2)
	tree.Expand(p2)
	pump(lambda: tree.GetItemData(p2).get("loaded"))
	local = childNodes(dlg, p2)[-1]
	R.check("FUN-20 local file shown as not available", tree.GetItemText(local) == "Gravação caseira, by Eu (not available to play)", tree.GetItemText(local))
	tree.SelectItem(local)
	R.check("FUN-20 Add and Remove disabled on a song that cannot be played", not dlg.addButton.IsEnabled() and not dlg.removeButton.IsEnabled())
	userSelect(dlg, local)
	R.check("FUN-26 the button does not offer to play a song that cannot be played", dlg.playButton.GetLabel() == "&Play/pause", dlg.playButton.GetLabel())
	n = len(nvda_stubs.spoken())
	activate(dlg)
	R.check("FUN-20 Enter on it explains", waitSpoken(n, lambda s: s == "This song is not available to play."), spokenSince(n))

	p5 = findTop(dlg, "Playlist 5 ")
	R.check("FUN-20 playlist of someone else shows no song count", tree.GetItemText(p5) == "Playlist 5 - Someone", tree.GetItemText(p5))
	tree.SelectItem(p5)
	n = len(nvda_stubs.spoken())
	tree.Expand(p5)
	pump(lambda: tree.GetItemData(p5).get("loaded"))
	R.check("FUN-20 songs of someone else's playlist: explained, not an error", childTexts(dlg, p5) == ["Spotify only shows the songs of playlists that are yours or that you collaborate on."] and waitSpoken(n, lambda s: s.startswith("Spotify only shows")), (childTexts(dlg, p5), spokenSince(n)))

	# add a song to an open playlist: it is read again
	tree.SelectItem(first)
	original = mainDialog.wx.SingleChoiceDialog
	mainDialog.wx.SingleChoiceDialog = FakeChoice
	try:
		FakeChoice.answer = wx.ID_OK
		FakeChoice.selection = "Playlist 3"
		click(dlg.addButton)
		ok = pump(lambda: len(childTexts(dlg, p3)) == 4)
		R.check("FUN-20 adding a song refreshes the open playlist", ok, childTexts(dlg, p3))
	finally:
		mainDialog.wx.SingleChoiceDialog = original

	# -- remove songs (1.3.0) ---------------------------------------------------------------------------
	tree.Collapse(p3)
	tree.Expand(p3)
	pump(lambda: tree.GetItemData(p3).get("loaded"))
	songs = childNodes(dlg, p3)
	second = songs[1]
	victim = tree.GetItemData(second)["item"]
	before = [e["item"]["uri"] for e in [p for p in MOCK.playlists if p["id"] == "p0000003"][0]["entries"]]
	userSelect(dlg, second)
	R.check("FUN-25 Remove from playlist enabled on a song of your playlist", dlg.removeButton.IsEnabled())
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
	nBoxes = len(RECORD["messageBoxes"])
	click(dlg.removeButton)
	R.check("FUN-25 removing asks first; No keeps the song", len(RECORD["messageBoxes"]) == nBoxes + 1 and RECORD["messageBoxes"][-1].startswith("Remove %s" % victim["name"]) and not MOCK.removed, RECORD["messageBoxes"][-1:])
	nativeKey(dlg, 0x2E)  # Delete on a song
	pump(timeout=0.3)
	R.check("FUN-25 Delete key on a song also asks to remove it", len(RECORD["messageBoxes"]) == nBoxes + 2 and RECORD["messageBoxes"][-1].startswith("Remove "))
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
	n = len(nvda_stubs.spoken())
	click(dlg.removeButton)
	ok = waitSpoken(n, lambda s: s == "%s removed from Playlist 3" % victim["name"])
	after = [e["item"]["uri"] for e in [p for p in MOCK.playlists if p["id"] == "p0000003"][0]["entries"]]
	R.check("FUN-25 song removed on Spotify", ok and victim["uri"] not in after and len(after) == len(before) - before.count(victim["uri"]), (spokenSince(n), after))
	pump(lambda: tree.GetItemData(p3).get("loaded") and len(childNodes(dlg, p3)) == len(after))
	R.check("FUN-25 the playlist is shown again without the song", [tree.GetItemData(c)["item"]["uri"] for c in childNodes(dlg, p3)] == after)
	R.check("FUN-25 the selection stays at the same place", tree.GetSelection() == childNodes(dlg, p3)[min(1, len(after) - 1)])
	R.check("FUN-25 the playlist name shows the new number of songs", tree.GetItemText(p3).endswith(", %d songs" % len(after)), tree.GetItemText(p3))
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK
	dup = [p for p in MOCK.playlists if p["id"] == "p0000007"][0]
	dup["entries"] = [{"added_at": "x", "is_local": False, "item": t} for t in (TRACKS[0], TRACKS[2], TRACKS[0])]
	p7 = findTop(dlg, "Playlist 7 ")
	tree.Expand(p7)
	pump(lambda: tree.GetItemData(p7).get("loaded"))
	userSelect(dlg, childNodes(dlg, p7)[0])
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
	click(dlg.removeButton)
	R.check("FUN-25 a repeated song: the question says every copy is removed", "is 2 times in the playlist" in RECORD["messageBoxes"][-1], RECORD["messageBoxes"][-1:])
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK
	tree.Collapse(p7)

	# -- big playlist: every song, real count (1.3.0) -------------------------------------------------------
	big = [p for p in MOCK.playlists if p["id"] == "p0000008"][0]
	big["entries"] = [{"added_at": "2026-01-01T00:00:00Z", "is_local": False, "item": TRACKS[i % 6]} for i in range(2500)]
	plugin.service.library.forget("p0000008")
	p8 = findTop(dlg, "Playlist 8 ")
	userSelect(dlg, p8)
	n = len(nvda_stubs.spoken())
	tree.Expand(p8)
	ok = pump(lambda: tree.GetItemData(p8).get("loaded"), 60)
	R.check("FUN-24 a playlist with 2500 songs shows all of them", ok and len(childNodes(dlg, p8)) == 2500, len(childNodes(dlg, p8)))
	R.check("FUN-24 the real number is announced (Loading 2500 songs…, 2500 songs)", waitSpoken(n, lambda s: s == "2500 songs") and "Loading 2500 songs…" in spokenSince(n), spokenSince(n))
	R.check("FUN-24 the playlist name shows the real number", tree.GetItemText(p8) == "Playlist 8 - Wellington, 2500 songs", tree.GetItemText(p8))
	tree.Collapse(p8)

	# -- sort ------------------------------------------------------------------------------------------
	def norm(text):
		import unicodedata

		return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()

	class SortAnswer:
		values = {"key": "name", "descending": False, "save": False}
		canSave = []

	def fakeSortModal(self):
		SortAnswer.canSave.append(self.saveCheck is not None)
		v = SortAnswer.values
		self.keyChoice.SetSelection(mainDialog.SORT_KEYS.index(v["key"]))
		self.directionChoice.SetSelection(1 if v["descending"] else 0)
		if self.saveCheck is not None:
			self.saveCheck.SetValue(v["save"])
		return wx.ID_OK

	originalSort = mainDialog.SortDialog.ShowModal
	mainDialog.SortDialog.ShowModal = fakeSortModal
	try:
		tree.SelectItem(p3)
		n = len(nvda_stubs.spoken())
		click(dlg.sortButton)
		names = [tree.GetItemData(c)["item"]["name"] for c in childNodes(dlg, p3)]
		R.check("FUN-22 sort by title (accents ignored: Águas before Chega)", names == sorted(names, key=norm) and waitSpoken(n, lambda s: s == "Playlist 3 sorted by Title"), (names, spokenSince(n)))
		R.check("FUN-22 the playlist stays selected after sorting", tree.GetSelection() == p3)
		SortAnswer.values = {"key": "artists", "descending": True, "save": False}
		click(dlg.sortButton)
		artists = [tree.GetItemData(c)["item"]["artists"] for c in childNodes(dlg, p3)]
		R.check("FUN-22 sort by artist, descending", artists == sorted(artists, key=norm, reverse=True), artists)
		R.check("FUN-22 sort only changes this window (Spotify untouched)", not MOCK.reorders)
		R.check("FUN-22 the chosen order is remembered for the playlist", plugin.service.library.sortPref("p0000003") == ("artists", True))
		R.check("FUN-22 Save on Spotify offered for the user's own playlist", SortAnswer.canSave[-1] is True)
		tree.SelectItem(p5)
		click(dlg.sortButton)
		R.check("FUN-22 Save on Spotify not offered for someone else's playlist", SortAnswer.canSave[-1] is False)

		# save the order on Spotify
		tree.SelectItem(p3)
		SortAnswer.values = {"key": "name", "descending": False, "save": True}
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
		click(dlg.sortButton)
		pump(timeout=0.3)
		R.check("FUN-22 answering No does not change Spotify", not MOCK.reorders)
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
		n = len(nvda_stubs.spoken())
		click(dlg.sortButton)
		ok = waitSpoken(n, lambda s: s == "New order of Playlist 3 saved on Spotify")
		entries = [p for p in MOCK.playlists if p["id"] == "p0000003"][0]["entries"]
		saved = [e["item"]["name"] for e in entries]
		R.check("FUN-22 order saved on Spotify, song by song", ok and saved == sorted(saved, key=norm) and MOCK.reorders, (saved, spokenSince(n)))
		R.check("FUN-22 each move uses the snapshot of the previous one", all(r[3] == "snap-%d" % i for i, r in enumerate(MOCK.reorders[1:], 1)) and MOCK.reorders[0][3] is None, MOCK.reorders)
		pump(lambda: tree.GetItemData(p3).get("loaded"))
		R.check("FUN-22 the playlist is read again after saving", [tree.GetItemData(c)["item"]["name"] for c in childNodes(dlg, p3)] == saved)
		R.check("FUN-22 after saving, the view follows Spotify's order", plugin.service.library.sortPref("p0000003") == ("position", False))
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK
	finally:
		mainDialog.SortDialog.ShowModal = originalSort
	sd = mainDialog.SortDialog(dlg, "Playlist 3", "addedAt", True, canSave=True)
	R.check("FUN-22 sort dialog starts with the current choice", sd.values() == {"key": "addedAt", "descending": True, "save": False}, sd.values())
	sd.Destroy()

	# -- Liked Songs (1.5.0) -----------------------------------------------------------------------------
	def likedTexts():
		return [tree.GetItemData(c)["item"]["name"] for c in childNodes(dlg, findTop(dlg, "Liked Songs"))]

	def openLiked():
		node = findTop(dlg, "Liked Songs")
		tree.Expand(node)
		pump(lambda: tree.GetItemData(node).get("loaded"))
		return node

	def lastPlayBody():
		return json.loads([r for r in MOCK.requests if r["path"] == "/v1/me/player/play"][-1]["body"])

	liked = openLiked()
	R.check("FUN-28 opening Liked Songs shows them, newest first", likedTexts() == [TRACKS[i]["name"] for i in (5, 1, 2)], likedTexts())
	R.check("FUN-28 its name shows the number of songs", tree.GetItemText(liked) == "Liked Songs, 3 songs", tree.GetItemText(liked))
	userSelect(dlg, liked)
	R.check("FUN-28 Liked Songs can be played and sorted, not deleted", dlg.playButton.GetLabel() == "&Play Liked Songs" and dlg.sortButton.IsEnabled() and not dlg.deleteButton.IsEnabled())
	nBoxes = len(RECORD["messageBoxes"])
	nativeKey(dlg, 0x2E)
	pump(timeout=0.3)
	R.check("FUN-28 Delete key does nothing on Liked Songs", len(RECORD["messageBoxes"]) == nBoxes and findTop(dlg, "Liked Songs") is not None)
	n = len(nvda_stubs.spoken())
	click(dlg.playButton)
	ok = waitSpoken(n, lambda s: s == "Playing Liked Songs")
	R.check("FUN-28 plays the liked songs in order", ok and lastPlayBody().get("uris") == [TRACKS[i]["uri"] for i in (5, 1, 2)], (spokenSince(n), lastPlayBody()))
	userSelect(dlg, childNodes(dlg, liked)[1])
	n = len(nvda_stubs.spoken())
	activate(dlg)
	ok = waitSpoken(n, lambda s: s == "Playing " + TRACKS[1]["name"])
	R.check("FUN-28 Enter on a liked song plays from it on", ok and lastPlayBody().get("uris") == [TRACKS[i]["uri"] for i in (1, 2)], (spokenSince(n), lastPlayBody()))

	original = mainDialog.wx.SingleChoiceDialog
	mainDialog.wx.SingleChoiceDialog = FakeChoice
	FakeChoice.selection = "Liked Songs"
	try:
		MOCK.player["item"] = TRACKS[0]
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		ok = waitSpoken(n, lambda s: s == "Garota de Ipanema added to Liked Songs")
		R.check("FUN-28 NVDA+Alt+L adds the current song to Liked Songs", ok and MOCK.liked[0]["track"] == TRACKS[0] and len(MOCK.liked) == 4, spokenSince(n))
		R.check("FUN-28 the open Liked Songs shows the new song", pump(lambda: len(likedTexts()) == 4 and likedTexts()[0] == TRACKS[0]["name"]), likedTexts())

		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
		userSelect(dlg, childNodes(dlg, liked)[0])
		n = len(nvda_stubs.spoken())
		click(dlg.removeButton)
		ok = waitSpoken(n, lambda s: s == "Garota de Ipanema removed from Liked Songs")
		R.check("FUN-28 a song can be removed from Liked Songs", ok and len(MOCK.liked) == 3 and TRACKS[0] not in [e["track"] for e in MOCK.liked], spokenSince(n))
		pump(lambda: len(likedTexts()) == 3)

		userSelect(dlg, childNodes(dlg, liked)[1])
		n = len(nvda_stubs.spoken())
		MOCK.liked = [e for e in MOCK.liked if e["track"] != TRACKS[1]]
		click(dlg.addButton)
		R.check("FUN-28 Add to playlist in the window also offers Liked Songs", waitSpoken(n, lambda s: s == TRACKS[1]["name"] + " added to Liked Songs") and MOCK.liked[0]["track"] == TRACKS[1], spokenSince(n))

		dlg.kindChoice.SetSelection(mainDialog.KIND_IN_PLAYLISTS)
		dlg.searchEdit.SetValue("evidencias")
		dlg.onSearch(None)
		pump(lambda: dlg.listKind == "inPlaylists", 15)
		R.check("FUN-28 Songs in my playlists also searches Liked Songs", topTexts(dlg) and topTexts(dlg)[0].startswith("Liked Songs") and likedTexts() == [TRACKS[5]["name"]], topTexts(dlg)[:2])
		click(dlg.myPlaylistsButton)
		pump(lambda: dlg.listKind == "myPlaylists")

		# signed in before 1.5.0: no permission for Liked Songs yet
		data = plugin.service.store.get("session")
		data["scope"] = "playlist-read-private user-modify-playback-state"
		plugin.service.store.set("session", data)
		plugin.service.library.forget()
		browser = useBrowser()
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
		nBoxes = len(RECORD["messageBoxes"])
		tree.Expand(findTop(dlg, "Liked Songs"))
		pump(lambda: len(RECORD["messageBoxes"]) > nBoxes)
		R.check("FUN-29 old sign-in: opening Liked Songs asks for the permission", len(RECORD["messageBoxes"]) == nBoxes + 1 and "permission" in RECORD["messageBoxes"][-1] and not tree.IsExpanded(findTop(dlg, "Liked Songs")), RECORD["messageBoxes"][nBoxes:])
		R.check("FUN-29 answering No opens no page and stays signed in", not browser.urls and plugin.service.signedIn)
		before = len(MOCK.liked)
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		R.check("FUN-29 old sign-in: NVDA+Alt+L into Liked Songs says what to do", waitSpoken(n, lambda s: s.startswith("Liked Songs needs a new Spotify permission")) and len(MOCK.liked) == before, spokenSince(n))
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
		useBrowser("nothing")
		dlg.offerLibraryPermission()
		R.check("FUN-29 while waiting for the browser it can be cancelled", dlg.signInButton.IsShown() and dlg.signInButton.GetLabel() == "Cancel sign-&in" and not dlg.signOutButton.IsShown())
		dlg.onSignIn(None)
		pump(lambda: dlg._signInCancel is None)
		R.check("FUN-29 cancelling keeps the current session", plugin.service.signedIn and dlg.signOutButton.IsShown() and not dlg.signInButton.IsShown())
		useBrowser()
		n = len(nvda_stubs.spoken())
		tree.Expand(findTop(dlg, "Liked Songs"))
		R.check("FUN-29 answering Yes signs in again with the permission", waitSpoken(n, lambda s: s.startswith("Signed in to Spotify")) and plugin.service.session.canUseLibrary, spokenSince(n))
		waitSpoken(n, lambda s: s.startswith("Results: my playlists"))
		openLiked()
		R.check("FUN-29 Liked Songs opens after allowing", len(likedTexts()) == len(MOCK.liked), likedTexts())
		nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK
	finally:
		mainDialog.wx.SingleChoiceDialog = original

	# -- delete ------------------------------------------------------------------------------------------
	p4 = findTop(dlg, "Playlist 4 ")
	tree.SelectItem(p4)
	R.check("FUN-23 Delete playlist enabled on a playlist", dlg.deleteButton.IsEnabled())
	countBefore = len(topTexts(dlg))
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
	nBoxes = len(RECORD["messageBoxes"])
	click(dlg.deleteButton)
	R.check("FUN-23 deleting asks first; No keeps it", len(RECORD["messageBoxes"]) == nBoxes + 1 and "Recover playlists" in RECORD["messageBoxes"][-1] and not MOCK.deleted)
	nativeKey(dlg, 0x2E)  # Delete
	pump(timeout=0.3)
	R.check("FUN-23 Delete key on a playlist also asks", len(RECORD["messageBoxes"]) == nBoxes + 2)
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
	n = len(nvda_stubs.spoken())
	click(dlg.deleteButton)
	ok = waitSpoken(n, lambda s: s == "Playlist Playlist 4 deleted")
	R.check("FUN-23 playlist deleted on Spotify (removed from the library)", ok and MOCK.deleted == ["p0000004"] and not any(p["id"] == "p0000004" for p in MOCK.playlists), spokenSince(n))
	req = [r for r in MOCK.requests if r["method"] == "DELETE"][-1]
	R.check("FUN-23 uses DELETE /me/library with the playlist URI", req["path"] == "/v1/me/library" and req["query"]["uris"] == "spotify:playlist:p0000004", req)
	R.check("FUN-23 removed from the tree and the count updated", findTop(dlg, "Playlist 4 ") is None and len(topTexts(dlg)) == countBefore - 1 and dlg.resultsLabel.GetLabel().endswith("(%d)" % (countBefore - 1)))
	R.check("FUN-23 selection moves to the next playlist", tree.GetSelection().IsOk() and tree.GetItemText(tree.GetSelection()).startswith("Playlist 5"), tree.GetItemText(tree.GetSelection()))
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK

	# -- search inside my playlists ---------------------------------------------------------------------
	dlg.kindChoice.SetSelection(mainDialog.KIND_IN_PLAYLISTS)
	dlg.searchEdit.SetValue("AGUAS de marco")
	n = len(nvda_stubs.spoken())
	plugin.service.library.forget()
	requestsBefore = len(MOCK.requests)
	dlg.onSearch(None)
	pump(lambda: dlg.listKind == "inPlaylists", 15)
	mine = [p for p in MOCK.playlists if p["owner"]["id"] == mock_spotify.USER_ID]
	expected = [p["name"] for p in mine if any(e["item"].get("name") == "Águas de Março" for e in p["entries"])]
	shown = [t.split(" - ")[0] for t in topTexts(dlg)]
	R.check("FUN-21 search inside the playlists ignores accents and case", shown == expected and expected, (shown, expected))
	R.check("FUN-21 each playlist found is open with only the matching songs", all(tree.IsExpanded(nd) and childTexts(dlg, nd) and all(c.startswith("Águas de Março") for c in childTexts(dlg, nd)) for nd in [findTop(dlg, x + " ") for x in shown]))
	total = sum(len(childTexts(dlg, findTop(dlg, x + " "))) for x in shown)
	R.check("FUN-21 result announced with songs and playlists", waitSpoken(n, lambda s: s == "%d songs found in %d playlists" % (total, len(shown))), spokenSince(n))
	R.check("FUN-21 list name says how many songs", dlg.resultsLabel.GetLabel() == "&Results: songs in my playlists (%d)" % total, dlg.resultsLabel.GetLabel())
	others = {"/v1/playlists/%s/items" % p["id"] for p in MOCK.playlists if p["owner"]["id"] != mock_spotify.USER_ID}
	asked = [r["path"] for r in MOCK.requests[requestsBefore:] if r["method"] == "GET" and r["path"].startswith("/v1/playlists/")]
	R.check("FUN-21 only the user's playlists are searched (others never requested)", asked and not (set(asked) & others), sorted(set(asked) & others))
	first = childNodes(dlg, findTop(dlg, shown[0] + " "))[0]
	tree.SelectItem(first)
	n = len(nvda_stubs.spoken())
	activate(dlg)
	R.check("FUN-21 a song found plays inside its playlist", waitSpoken(n, lambda s: s == "Playing Águas de Março") and MOCK.player["context"]["uri"].endswith(":" + [p["id"] for p in mine if p["name"] == shown[0]][0]), spokenSince(n))
	dlg.searchEdit.SetValue("xyz-nada")
	n = len(nvda_stubs.spoken())
	dlg.onSearch(None)
	R.check("FUN-21 nothing found inside the playlists", waitSpoken(n, lambda s: s == "Nothing found."), spokenSince(n))
	dlg.kindChoice.SetSelection(mainDialog.KIND_TRACK)
	dlg.searchEdit.SetValue("ipanema")
	dlg.onSearch(None)
	pump(lambda: dlg.listKind == "tracks")
	click(dlg.myPlaylistsButton)
	pump(lambda: dlg.listKind == "myPlaylists")

	# -- shortcuts ---------------------------------------------------------------------------------
	n = len(nvda_stubs.spoken())
	plugin.script_nextTrack(None)
	R.check("FUN-05 NVDA+Alt+Right: next song announced", waitSpoken(n, lambda s: s == "Garota de Ipanema, by Tom Jobim" or ", by " in s), spokenSince(n))
	n = len(nvda_stubs.spoken())
	plugin.script_previousTrack(None)
	R.check("FUN-05 NVDA+Alt+Left: previous song announced", waitSpoken(n, lambda s: ", by " in s), spokenSince(n))
	n = len(nvda_stubs.spoken())
	plugin.script_volumeUp(None)
	R.check("FUN-05 NVDA+Alt+Up: volume up 10", waitSpoken(n, lambda s: s == "Volume 60%"), spokenSince(n))
	config.conf["SpotifyNVDA"]["volumeStep"] = 25
	n = len(nvda_stubs.spoken())
	plugin.script_volumeDown(None)
	R.check("FUN-05 NVDA+Alt+Down: volume down by the configured step", waitSpoken(n, lambda s: s == "Volume 35%"), spokenSince(n))
	config.conf["SpotifyNVDA"]["volumeStep"] = 10
	n = len(nvda_stubs.spoken())
	plugin.script_playPause(None)
	R.check("FUN-05 NVDA+Alt+Space pauses", waitSpoken(n, lambda s: s == "Paused"), spokenSince(n))
	n = len(nvda_stubs.spoken())
	plugin.script_nowPlaying(None)
	R.check("FUN-11 NVDA+Alt+A says what is paused", waitSpoken(n, lambda s: s.startswith("Paused: ")), spokenSince(n))

	# -- add the song that is playing to a playlist (1.4.0) ------------------------------------------
	current = dict(MOCK.player["item"])
	target = [p for p in MOCK.playlists if p["id"] == "p0000003"][0]
	original = mainDialog.wx.SingleChoiceDialog

	class ChoiceWithShortcut(FakeChoice):
		"""The shortcut is pressed again while the choice is open."""
		raised = []

		def ShowModal(self):
			plugin.addCurrentToPlaylist()
			return wx.ID_CANCEL

		def Raise(self):
			ChoiceWithShortcut.raised.append(1)

	mainDialog.wx.SingleChoiceDialog = FakeChoice
	try:
		FakeChoice.answer = wx.ID_OK
		FakeChoice.selection = "Playlist 3"
		FakeChoice.shown.clear()
		p3 = findTop(dlg, "Playlist 3 ")
		tree.Expand(p3)
		pump(lambda: tree.GetItemData(p3).get("loaded"))
		count = len(childTexts(dlg, p3))
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		plugin.script_addCurrentToPlaylist(None)
		ok = waitSpoken(n, lambda s: s == "%s added to Playlist 3" % current["name"])
		R.check("FUN-27 NVDA+Alt+L adds the current song (also paused) to the chosen playlist", ok and target["tracks_added"][-1:] == [current["uri"]], spokenSince(n))
		R.check("FUN-27 the choice names the song and offers only the user's own playlists", FakeChoice.shown and current["name"] in FakeChoice.shown[0][0] and "Playlist 3" in FakeChoice.shown[0][2] and "Playlist 5" not in FakeChoice.shown[0][2], FakeChoice.shown[:1])
		R.check("FUN-27 pressing it twice opens a single choice", len(FakeChoice.shown) == 1, len(FakeChoice.shown))
		R.check("FUN-27 the open playlist in the window shows the new song", pump(lambda: len(childTexts(dlg, p3)) == count + 1), childTexts(dlg, p3))

		FakeChoice.answer = wx.ID_CANCEL
		before = list(target["tracks_added"])
		FakeChoice.shown.clear()
		plugin.script_addCurrentToPlaylist(None)
		pump(lambda: FakeChoice.shown)
		pump(timeout=0.5)
		R.check("FUN-27 cancelling the choice adds nothing", FakeChoice.shown and target["tracks_added"] == before)
		FakeChoice.answer = wx.ID_OK

		mainDialog.wx.SingleChoiceDialog = ChoiceWithShortcut
		FakeChoice.shown.clear()
		plugin.script_addCurrentToPlaylist(None)
		pump(lambda: ChoiceWithShortcut.raised)
		R.check("FUN-27 pressed with the choice open: brings it to the front, no second one", ChoiceWithShortcut.raised == [1] and len(FakeChoice.shown) == 1)
		mainDialog.wx.SingleChoiceDialog = FakeChoice

		MOCK.fail("POST", "/v1/playlists/p0000003/items", 403, {"error": {"status": 403, "message": "no"}})
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		R.check("FUN-27 refused by Spotify: explained, and not announced as added", waitSpoken(n, lambda s: s == "Spotify did not allow this action.") and not any("added to" in s for s in spokenSince(n)), spokenSince(n))

		FakeChoice.shown.clear()
		FakeChoice.answer = wx.ID_CANCEL
		saved = MOCK.playlists
		MOCK.playlists = [p for p in saved if p["owner"]["id"] != mock_spotify.USER_ID]
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		pump(lambda: FakeChoice.shown)
		pump(timeout=0.3)
		R.check("FUN-28 without a playlist of your own NVDA+Alt+L still offers Liked Songs", FakeChoice.shown and FakeChoice.shown[0][2] == ["Liked Songs"], FakeChoice.shown)
		FakeChoice.shown.clear()
		MOCK.player["item"] = dict(current, uri="spotify:episode:e0000001")
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		R.check("FUN-27 podcast episode without a playlist of your own: says how to create one", waitSpoken(n, lambda s: s.startswith("You have no playlist of your own yet. Press NVDA+Alt+P")) and not FakeChoice.shown, spokenSince(n))
		MOCK.playlists = saved
		FakeChoice.answer = wx.ID_OK

		MOCK.player["item"] = {"name": "Gravação caseira", "uri": "spotify:local:::Gravacao:120", "is_local": True}
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		R.check("FUN-27 a local file cannot be added: explained", waitSpoken(n, lambda s: s == "What is playing cannot be added to a playlist.") and not FakeChoice.shown, spokenSince(n))
		player, MOCK.player = MOCK.player, None
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		R.check("FUN-27 nothing playing: announced", waitSpoken(n, lambda s: s == "Nothing is playing on Spotify.") and not FakeChoice.shown, spokenSince(n))
		MOCK.player = player
		MOCK.player["item"] = current

		# without the Spotify window
		closeWindow()
		before = len(target["tracks_added"])
		n = len(nvda_stubs.spoken())
		plugin.script_addCurrentToPlaylist(None)
		ok = waitSpoken(n, lambda s: s == "%s added to Playlist 3" % current["name"])
		R.check("FUN-27 works with the Spotify window closed, without opening it", ok and len(target["tracks_added"]) == before + 1 and mainDialog.SpotifyDialog._instance is None, spokenSince(n))
	finally:
		mainDialog.wx.SingleChoiceDialog = original
	plugin.openWindow()
	dlg = mainDialog.SpotifyDialog._instance
	pump(lambda: dlg.listKind == "myPlaylists")

	n = len(nvda_stubs.spoken())
	plugin.script_resumeLast(None)
	R.check("FUN-10 NVDA+Alt+U continues the last song", waitSpoken(n, lambda s: s.startswith("Continuing: ")) and MOCK.player["is_playing"], spokenSince(n))
	MOCK.player = None
	MOCK.activate("none")
	n = len(nvda_stubs.spoken())
	click(dlg.playButton)
	R.check("FUN-26 with nothing loaded the single button continues the last song", waitSpoken(n, lambda s: s.startswith("Continuing: ")) and MOCK.player["is_playing"], spokenSince(n))
	R.check("FUN-26 Continue last song and Play/pause buttons no longer exist", not hasattr(dlg, "resumeButton") and not hasattr(dlg, "playPauseButton"))
	MOCK.product = "free"
	n = len(nvda_stubs.spoken())
	plugin.script_playPause(None)
	R.check("FUN-12 without Premium the shortcut explains", waitSpoken(n, lambda s: "requires Spotify Premium" in s), spokenSince(n))
	MOCK.product = "premium"
	MOCK.player = None
	MOCK.activate("none")
	n = len(nvda_stubs.spoken())
	plugin.script_nowPlaying(None)
	R.check("FUN-11 nothing playing announced", waitSpoken(n, lambda s: s == "Nothing is playing on Spotify."), spokenSince(n))

	# -- settings panel --------------------------------------------------------------------------------
	frame = wx.Frame(None)
	panel = settingsPanel.SpotifySettingsPanel(frame)
	R.check("FUN-14 settings show the saved Client ID", panel.clientIdEdit.GetValue() == mock_spotify.CLIENT_ID)
	panel.portSpin.SetValue(9123)
	panel.onPort(wx.CommandEvent())
	R.check("FUN-14 redirect URI follows the port", panel.redirectEdit.GetValue() == "http://127.0.0.1:9123/callback", panel.redirectEdit.GetValue())
	panel.clientIdEdit.SetValue("not-a-client-id")
	nBoxes = len(RECORD["messageBoxes"])
	R.check("FUN-14 wrong Client ID format refused", panel.isValid() is False and len(RECORD["messageBoxes"]) == nBoxes + 1)
	panel.clientIdEdit.SetValue("  " + mock_spotify.CLIENT_ID.upper() + " ")
	panel.volumeSpin.SetValue(5)
	panel.launchCheck.SetValue(False)
	R.check("FUN-19 Keep the Spotify app hidden is on by default", panel.hideCheck.GetValue() is True)
	panel.hideCheck.SetValue(False)
	R.check("FUN-14 valid Client ID accepted", panel.isValid() is True)
	panel.onSave()
	conf = config.conf["SpotifyNVDA"]
	R.check("FUN-14 settings saved", conf["clientId"] == mock_spotify.CLIENT_ID.upper() and conf["port"] == 9123 and conf["volumeStep"] == 5 and conf["launchApp"] is False and conf["hideApp"] is False, dict(conf))
	R.check("FUN-14 Sign out enabled in settings while signed in", panel.signOutButton.IsEnabled())
	MOCK.devicesHidden = True
	plugin.launches.clear()
	plugin.service.player.launchApp = plugin._launchApp
	n = len(nvda_stubs.spoken())
	click(dlg.playButton)
	R.check("FUN-14 app not opened when the option is off", waitSpoken(n, lambda s: "No Spotify device" in s), spokenSince(n))
	MOCK.devicesHidden = False
	conf["launchApp"] = True
	calls = []
	original = SpotifyNVDA.launchSpotifyApp
	SpotifyNVDA.launchSpotifyApp = lambda hide=True: calls.append(hide)
	try:
		plugin._launchApp()
		conf["hideApp"] = True
		plugin._launchApp()
	finally:
		SpotifyNVDA.launchSpotifyApp = original
	R.check("FUN-19 the hide option reaches the background launcher", calls == [False, True], calls)
	conf["clientId"] = mock_spotify.CLIENT_ID

	# -- sign out ---------------------------------------------------------------------------------------
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.NO
	click(dlg.signOutButton)
	R.check("RF-09 answering No keeps the session", plugin.service.signedIn)
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.YES
	n = len(nvda_stubs.spoken())
	path = plugin.service.store.path
	click(dlg.signOutButton)
	R.check("RF-09 Sign out button signs out", not plugin.service.signedIn and not os.path.exists(path))
	R.check("RF-09 sign out announced", waitSpoken(n, lambda s: s.startswith("Signed out of Spotify")), spokenSince(n))
	R.check("RF-09 window back to the signed-out state", dlg.signInButton.IsShown() and not dlg.signOutButton.IsShown() and topTexts(dlg) == [])
	n = len(nvda_stubs.spoken())
	plugin.script_playPause(None)
	R.check("FUN-12 shortcut without account says how to sign in", waitSpoken(n, lambda s: s.startswith("You are not signed in")), spokenSince(n))
	n = len(nvda_stubs.spoken())
	plugin.script_addCurrentToPlaylist(None)
	R.check("FUN-27 NVDA+Alt+L without account says how to sign in", waitSpoken(n, lambda s: s.startswith("You are not signed in")), spokenSince(n))
	n = len(nvda_stubs.spoken())
	plugin.script_signOut(None)
	R.check("RF-09 Sign out command without account explains", waitSpoken(n, lambda s: s.startswith("You are not signed in")), spokenSince(n))

	# sign out from the settings panel and from the command
	dlg = None
	closeWindow()
	signInThroughWindow(plugin)
	panel2 = settingsPanel.SpotifySettingsPanel(frame)
	click(panel2.signOutButton)
	R.check("RF-09 Sign out from the settings", not plugin.service.signedIn and not panel2.signOutButton.IsEnabled())
	d = mainDialog.SpotifyDialog._instance
	R.check("RF-09 open window follows a sign out made elsewhere", d is not None and d.signInButton.IsShown())
	closeWindow()
	signInThroughWindow(plugin)
	plugin.script_signOut(None)
	pump(lambda: not plugin.service.signedIn)
	R.check("RF-09 Sign out command (after confirming)", not plugin.service.signedIn)
	nvda_stubs.MESSAGEBOX_ANSWER["value"] = wx.OK
	closeWindow()
	frame.Destroy()

	# -- terminate -----------------------------------------------------------------------------------
	plugin.openWindow()
	plugin.terminate()
	R.check("FUN-15 terminate closes the window and removes the settings panel", mainDialog.SpotifyDialog._instance is None and settingsPanel.SpotifySettingsPanel not in gui.settingsDialogs.NVDASettingsDialog.categoryClasses)
	R.check("FUN-15 no unexpected errors in the log", not RECORD["logErrors"], RECORD["logErrors"])


if __name__ == "__main__":
	try:
		run()
	except Exception:
		import traceback

		traceback.print_exc()
		R.check("suite finished without crashing", False, traceback.format_exc()[-500:])
	sys.exit(R.finish())
