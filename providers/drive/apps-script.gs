// ChurchKit's Drive script: the way "apps-script" into Google Drive.
//
// It lives in the church's own Google account and does three things, for two folders
// only: lists the folder recordings arrive in, hands over a file from that folder in
// parts, and moves a file from that folder to the done folder. It refuses anything
// else. docs/from-drive.md says how to put it in place; in short:
//
// 1. Signed in as the church, open script.google.com, New project. Paste this file.
// 2. Put the two folders' ids below, from each folder's address in Drive (the part
//    after /folders/). They stay here, in the church's account, and are never written
//    in the church's repository.
// 3. Put a file named kit-test.txt in the arrivals folder and run testMove (at the
//    bottom) from the editor. Google asks to approve the script; it then moves the file.
// 4. Deploy, New deployment, Web app: execute as the church's account, who has access:
//    anyone. Authorise what Google asks (Drive, and reaching Drive's web address).
// 5. Keep the web app's address as DRIVE_SCRIPT_URL on the machine that runs the kit.
//    Anyone with the address can do the three things above and nothing more, so treat
//    it as a key. If it leaks, deploy again for a new address.

var INBOX_ID = 'ARRIVALS_FOLDER_ID';
var DONE_ID = 'DONE_FOLDER_ID';
var PART = 8 * 1024 * 1024; // how much of a file one answer carries

function doPost(e) {
  try {
    return answer(handle(JSON.parse(e.postData.contents)));
  } catch (err) {
    return answer({ ok: false, error: String(err) });
  }
}

function answer(value) {
  return ContentService.createTextOutput(JSON.stringify(value)).setMimeType(ContentService.MimeType.JSON);
}

function inArrivals(file) {
  var parents = file.getParents();
  while (parents.hasNext()) {
    if (parents.next().getId() === INBOX_ID) return true;
  }
  return false;
}

function handle(asked) {
  var inbox = DriveApp.getFolderById(INBOX_ID);
  var done = DriveApp.getFolderById(DONE_ID);
  if (asked.action === 'check') {
    return { ok: true, inbox: inbox.getName(), done: done.getName() };
  }
  if (asked.action === 'list') {
    var out = [];
    var files = inbox.getFiles();
    while (files.hasNext()) {
      var f = files.next();
      out.push({ id: f.getId(), name: f.getName(), size: f.getSize(), modified: f.getLastUpdated().toISOString() });
    }
    return { ok: true, files: out };
  }
  var file = DriveApp.getFileById(String(asked.id || ''));
  if (!inArrivals(file)) {
    return { ok: false, error: 'that file is not in the arrivals folder' };
  }
  if (asked.action === 'read') {
    var size = file.getSize();
    var start = Number(asked.start || 0);
    if (start >= size) return { ok: true, start: start, data: '' };
    var end = Math.min(start + PART, size) - 1;
    var got = UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/' + file.getId() + '?alt=media', {
      headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken(), Range: 'bytes=' + start + '-' + end },
      muteHttpExceptions: true
    });
    if (got.getResponseCode() >= 300) {
      return { ok: false, error: 'Drive answered ' + got.getResponseCode() };
    }
    return { ok: true, start: start, data: Utilities.base64Encode(got.getContent()) };
  }
  if (asked.action === 'file') {
    file.moveTo(done);
    return { ok: true, name: file.getName() };
  }
  return { ok: false, error: 'unknown action' };
}

// Run this once from the script editor, with a file named kit-test.txt in the arrivals
// folder: it moves that file to the done folder, which proves the move and has Google
// ask for its approval before the script is deployed.
function testMove() {
  var files = DriveApp.getFolderById(INBOX_ID).getFilesByName('kit-test.txt');
  if (!files.hasNext()) throw new Error('Put a file named kit-test.txt in the arrivals folder first.');
  var file = files.next();
  file.moveTo(DriveApp.getFolderById(DONE_ID));
  Logger.log('moved ' + file.getName() + ' to ' + DriveApp.getFolderById(DONE_ID).getName());
}
