// Drive mover endpoint. Lives in the script project bound to the upload
// form, alongside the submission notifier. See README.md in this folder for
// why this exists and how to rebuild it.
//
// Fill in the two folder ids from the church Drive. They are kept out of
// this repository on purpose.

function doPost(e) {
  var body = JSON.parse(e.postData.contents);
  var fileId = body.fileId;
  var uploadFolderId = 'UPLOAD_FOLDER_ID';
  var doneFolderId = 'DONE_FOLDER_ID';
  var file = DriveApp.getFileById(fileId);
  var parents = file.getParents();
  var inUpload = false;
  while (parents.hasNext()) {
    if (parents.next().getId() === uploadFolderId) inUpload = true;
  }
  if (!inUpload) {
    return ContentService
      .createTextOutput(JSON.stringify({ ok: false, error: 'not in upload folder' }))
      .setMimeType(ContentService.MimeType.JSON);
  }
  file.moveTo(DriveApp.getFolderById(doneFolderId));
  return ContentService
    .createTextOutput(JSON.stringify({ ok: true, name: file.getName() }))
    .setMimeType(ContentService.MimeType.JSON);
}
