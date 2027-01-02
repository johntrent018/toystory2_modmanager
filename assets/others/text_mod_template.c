#include <windows.h>
#include <stdlib.h>
#include <string.h>

void UnlockDialogueBufferLimit() {
    BYTE* baseAddress = (BYTE*)GetModuleHandleA(NULL);
    PIMAGE_DOS_HEADER dosHeader = (PIMAGE_DOS_HEADER)baseAddress;
    PIMAGE_NT_HEADERS ntHeaders = (PIMAGE_NT_HEADERS)(baseAddress + dosHeader->e_lfanew);
    SIZE_T imageSize = ntHeaders->OptionalHeader.SizeOfImage;

    // Adresse du buffer interne de dialogues (512 octets) de Toy Story 2, relative à la base de toy2.exe.
    // Elle dépend de l'édition du jeu : le gestionnaire de mods remplace __DIALOGUE_BUFFER_ADDRESS__ à la génération.
    DWORD oldBufferAddr = (DWORD)(baseAddress + __DIALOGUE_BUFFER_ADDRESS__);

    // Allocation d'un nouveau buffer de 8192 octets
    const DWORD NEW_BUFFER_SIZE = 8192;
    BYTE* bigBuffer = (BYTE*)malloc(NEW_BUFFER_SIZE);
    if (bigBuffer == NULL) return;
    memset(bigBuffer, 0, NEW_BUFFER_SIZE);
    DWORD newBufferAddr = (DWORD)bigBuffer;

    for (SIZE_T i = 0; i <= imageSize - 4; i++) {
        if (*(DWORD*)(baseAddress + i) == oldBufferAddr) {
            DWORD oldProtect;
            VirtualProtect(baseAddress + i, 4, PAGE_EXECUTE_READWRITE, &oldProtect);
            *(DWORD*)(baseAddress + i) = newBufferAddr;
            VirtualProtect(baseAddress + i, 4, oldProtect, &oldProtect);

            // Cherche la limite 512 (0x00000200) dans les 32 octets autour de cette instruction pour la passer à 8192
            SIZE_T startSearch = (i >= 32) ? (i - 32) : 0;
            SIZE_T endSearch = (i + 32 <= imageSize - 4) ? (i + 32) : (imageSize - 4);
            for (SIZE_T j = startSearch; j <= endSearch; j++) {
                if (*(DWORD*)(baseAddress + j) == 512) {
                    VirtualProtect(baseAddress + j, 4, PAGE_EXECUTE_READWRITE, &oldProtect);
                    *(DWORD*)(baseAddress + j) = NEW_BUFFER_SIZE;
                    VirtualProtect(baseAddress + j, 4, oldProtect, &oldProtect);
                }
            }
        }
    }
}

void* FileOffsetToMemoryAddress(DWORD fileOffset) {
    BYTE* baseAddress = (BYTE*)GetModuleHandleA(NULL);
    PIMAGE_DOS_HEADER dosHeader = (PIMAGE_DOS_HEADER)baseAddress;
    PIMAGE_NT_HEADERS ntHeaders = (PIMAGE_NT_HEADERS)(baseAddress + dosHeader->e_lfanew);
    PIMAGE_SECTION_HEADER section = IMAGE_FIRST_SECTION(ntHeaders);

    for (WORD i = 0; i < ntHeaders->FileHeader.NumberOfSections; i++, section++) {
        if (fileOffset >= section->PointerToRawData && 
            fileOffset < section->PointerToRawData + section->SizeOfRawData) {
            DWORD rva = (fileOffset - section->PointerToRawData) + section->VirtualAddress;
            return (void*)(baseAddress + rva);
        }
    }
    return NULL;
}

void PatchBytes(DWORD fileOffset, const BYTE* data, SIZE_T size) {
    void* memAddr = FileOffsetToMemoryAddress(fileOffset);
    if (memAddr != NULL) {
        DWORD oldProtect;
        VirtualProtect(memAddr, size, PAGE_EXECUTE_READWRITE, &oldProtect);
        memcpy(memAddr, data, size);
        VirtualProtect(memAddr, size, oldProtect, &oldProtect);
    }
}

void RepointText(DWORD oldFileOffset, const BYTE* newData, SIZE_T sizeWithNull) {
    BYTE* baseAddress = (BYTE*)GetModuleHandleA(NULL);
    PIMAGE_DOS_HEADER dosHeader = (PIMAGE_DOS_HEADER)baseAddress;
    PIMAGE_NT_HEADERS ntHeaders = (PIMAGE_NT_HEADERS)(baseAddress + dosHeader->e_lfanew);

    DWORD oldMemAddr = (DWORD)FileOffsetToMemoryAddress(oldFileOffset);
    if (oldMemAddr == 0) return;

    BYTE* newBuffer = (BYTE*)malloc(sizeWithNull);
    if (newBuffer == NULL) return;
    memcpy(newBuffer, newData, sizeWithNull);
    DWORD newMemAddr = (DWORD)newBuffer;

    SIZE_T imageSize = ntHeaders->OptionalHeader.SizeOfImage;
    for (SIZE_T i = 0; i <= imageSize - 4; i++) {
        if (*(DWORD*)(baseAddress + i) == oldMemAddr) {
            DWORD oldProtect;
            VirtualProtect(baseAddress + i, 4, PAGE_EXECUTE_READWRITE, &oldProtect);
            *(DWORD*)(baseAddress + i) = newMemAddr;
            VirtualProtect(baseAddress + i, 4, oldProtect, &oldProtect);
        }
    }
}

void ApplyAllPatches() {
    UnlockDialogueBufferLimit();
    __PATCH_CALLS__
}

BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {
    if (fdwReason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinstDLL);
        ApplyAllPatches();
    }
    return TRUE;
}